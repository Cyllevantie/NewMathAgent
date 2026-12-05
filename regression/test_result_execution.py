"""Exercise the execution receipt with real small producer/evaluator processes."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from lib.check_coverage import capture
from lib.result_contract.core import audit, build, read, report
from lib.result_contract.execution import execute, execution_report
from lib.visualization.evidence import write_json


PRODUCER = '''import argparse, csv, json
from pathlib import Path
p = argparse.ArgumentParser()
p.add_argument('--fit'); p.add_argument('--select'); p.add_argument('--parameters'); p.add_argument('--out')
a = p.parse_args()
def rows(path):
    return json.loads(Path(path).read_text()) if path.endswith('.json') else list(csv.DictReader(open(path, newline='')))
fit, select = rows(a.fit), rows(a.select)
params = json.loads(Path(a.parameters).read_text())
Path(a.out).write_text(json.dumps({'objective': float(params['alpha']) + len(fit),
    'provided_fit': len(fit), 'provided_select': len(select), 'parameter_alpha': params['alpha']}))
'''

EVALUATOR = '''import argparse, csv, json, math
from pathlib import Path
p = argparse.ArgumentParser(); p.add_argument('--evaluation'); p.add_argument('--result')
a = p.parse_args()
data = json.loads(Path(a.evaluation).read_text()) if a.evaluation.endswith('.json') else list(csv.DictReader(open(a.evaluation, newline='')))
result = json.loads(Path(a.result).read_text())
print(json.dumps({'checks': [{'id': 'finite', 'passed': bool(data) and math.isfinite(result['objective']),
    'evidence': str(result['objective']) + ' on ' + str(len(data)) + ' actual evaluation rows'}]}))
'''


class ExecutionTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.text('code/producer.py', PRODUCER)
        self.text('code/evaluator.py', EVALUATOR)
        self.text('data/history.csv', 'time,case_id,day,value\n1,A,d1,1\n2,B,d2,2\n3,C,d3,3\n4,D,d4,4\n5,E,d5,5\n')
        self.text('data/evaluation.csv', 'time,case_id,day,value\n6,X,d6,6\n6,Y,d6,7\n7,X,d7,8\n')
        self.spec = self.variant('base', alpha=1)

    def text(self, path, value):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(value, encoding='utf-8')

    def put(self, path, value):
        write_json(self.root / path, value)

    def variant(self, name, *, alpha=1, capacity=10):
        output, params = 'results/'+name+'.json', 'code/'+name+'-params.json'
        self.put(params, dict(alpha=alpha, capacity=capacity))
        vspec = 'results/'+name+'-validation-spec.json'
        self.put(vspec, dict(schema_version=1, kind='custom', inputs=['data/history.csv', 'data/evaluation.csv', output],
                             script='code/evaluator.py', checks_required=['finite']))
        spec = dict(schema_version=1, problem_id='fixture', run_id='agent-label',
                    inputs=['data/history.csv', 'data/evaluation.csv'], scripts=['code/producer.py'],
                    metrics=[dict(id='score', label='Score', unit='1', scenario=name,
                                  source=output, pointer='/objective', precision=2)],
                    experiment=dict(schema_version=1, importance='primary', parameters=params,
                    producer=['code/producer.py', '--fit', '{partition:fit}', '--select', '{partition:select}',
                              '--parameters', '{parameters}', '--out', '{metric:score}'],
                    validation_spec=vspec, time_mode='temporal', decision_at=5,
                    partitions=dict(fit=dict(source='data/history.csv', role='fit', time_column='time', case_column='case_id', start=1, end=3),
                                    select=dict(source='data/history.csv', role='select', time_column='time', case_column='case_id', start=4, end=5),
                                    evaluation=dict(source='data/evaluation.csv', role='evaluate', time_column='time', case_column='case_id', start=6, end=7)),
                    evaluator=dict(partition='evaluation', argv=['--evaluation', '{partition:evaluation}', '--result', '{metric:score}']),
                    experimental_unit='case_id', resampling_unit='day', source_kind='predicted'))
        self.save(name, spec)
        return spec

    def save(self, name, spec):
        self.put('results/'+name+'-metric-spec.json', spec)

    def run_variant(self, name='base', *, registry=None):
        return execute(self.root, 'results/'+name+'-metric-spec.json',
                       registry_path=registry or 'results/registry.json')

    def baseline(self):
        return self.run_variant(registry='results/baseline-registry.json')

    def candidate(self, **kwargs):
        spec = self.variant('candidate', **kwargs)
        spec['experiment']['comparison'] = dict(baseline_registry='results/baseline-registry.json',
                                                allowed_changes=['alpha'], held_fixed=['capacity'])
        self.save('candidate', spec)
        return spec

    def test_real_process_receipt_uses_actual_partitions_parameters_and_evaluator(self):
        with patch.dict(os.environ, {'FMA_WORKFLOW_RUN_ID': 'driver-chain'}):
            registry = self.run_variant()
        receipt = registry['execution']
        self.assertNotEqual(receipt['execution_id'], self.spec['run_id'])
        self.assertEqual(receipt['workflow_run_id'], 'driver-chain')
        self.assertEqual(receipt['partitions']['fit']['count'], 3)
        self.assertEqual(receipt['partitions']['evaluation']['duplicate_count'], 1)
        self.assertEqual(read(self.root, 'results/base.json')['provided_select'], 2)
        self.assertEqual(read(self.root, 'results/base.json')['parameter_alpha'], 1)
        self.assertEqual(receipt['parameters']['values']['capacity'], 10)
        self.assertEqual(report(self.root)['status'], 'PASS')
        self.assertEqual(audit(self.root), [])

    def test_two_actual_variants_allow_intended_change_and_workflow_resume(self):
        with patch.dict(os.environ, {'FMA_WORKFLOW_RUN_ID': 'old-chain'}):
            baseline = self.baseline()
        self.candidate(alpha=2)
        with patch.dict(os.environ, {'FMA_WORKFLOW_RUN_ID': 'new-chain'}):
            candidate = self.run_variant('candidate')
        self.assertNotEqual(baseline['execution']['execution_id'], candidate['execution']['execution_id'])
        self.assertEqual(report(self.root)['status'], 'PASS')
        self.assertEqual(baseline['execution']['validation']['status'], 'PASS')

    def test_agent_execution_and_timestamps_are_ignored(self):
        self.spec['execution'] = {'execution_id': 'fake', 'started_at': 'fake'}
        self.spec['experiment']['run_id'] = 'fake'
        self.spec['experiment']['started_at'] = 'fake'
        self.spec['experiment']['fit_until'] = -999
        self.save('base', self.spec)
        measured = self.run_variant()['execution']
        self.assertNotEqual(measured['execution_id'], 'fake')
        self.assertNotEqual(measured['started_at'], 'fake')
        self.assertEqual(measured['partitions']['fit']['time_max'], '3')

    def test_build_cannot_mint_runner_evidence_and_preserves_timestamps(self):
        self.put('results/base.json', {'objective': 4})
        self.spec['execution'] = dict(schema_version=1, writer='lib.result_contract.execute')
        self.save('base', self.spec)
        registry = build(self.root, 'results/base-metric-spec.json')
        self.assertNotIn('execution', registry)
        self.assertEqual(execution_report(self.root)['status'], 'UNVERIFIED')
        measured = self.run_variant()['execution']
        rebuilt = build(self.root, 'results/base-metric-spec.json')
        self.assertEqual(rebuilt['execution'], measured)

    def test_future_selection_rejected_even_when_fit_is_historical(self):
        self.spec['experiment']['decision_at'] = 4
        self.save('base', self.spec)
        with self.assertRaisesRegex(ValueError, 'selection data exceeds'):
            self.run_variant()
        self.assertFalse((self.root/'results/registry.json').exists())

    def test_iso_time_partition(self):
        for name in ('history', 'evaluation'):
            text = (self.root/('data/'+name+'.csv')).read_text()
            for value in range(1, 8):
                text = text.replace('\n'+str(value)+',', '\n2025-01-0'+str(value)+'T00:00:00Z,')
            self.text('data/'+name+'.csv', text)
        design = self.spec['experiment']
        design['decision_at'] = '2025-01-05T00:00:00Z'
        for item in design['partitions'].values():
            for key in ('start', 'end'):
                item[key] = '2025-01-0'+str(item[key])+'T00:00:00Z'
        self.save('base', self.spec)
        self.run_variant()
        self.assertEqual(report(self.root)['status'], 'PASS')

    def test_json_partition_is_really_provided(self):
        for name in ('history', 'evaluation'):
            import csv
            with (self.root/('data/'+name+'.csv')).open() as stream:
                rows = list(csv.DictReader(stream))
            self.put('data/'+name+'.json', rows)
        for item in self.spec['experiment']['partitions'].values():
            item['source'] = item['source'].replace('.csv', '.json')
        self.save('base', self.spec)
        self.run_variant()
        self.assertEqual(report(self.root)['status'], 'PASS')

    def test_same_shape_different_case_multiset_is_not_comparable(self):
        self.baseline()
        candidate = self.candidate(alpha=2)
        self.text('data/other.csv', (self.root/'data/evaluation.csv').read_text().replace(',Y,', ',Z,'))
        candidate['experiment']['partitions']['evaluation']['source'] = 'data/other.csv'
        self.save('candidate', candidate)
        with self.assertRaisesRegex(ValueError, 'case IDs differ'):
            self.run_variant('candidate')
        self.assertFalse((self.root/'results/registry.json').exists())

    def test_duplicate_case_multiplicity_matters(self):
        self.baseline()
        candidate = self.candidate(alpha=2)
        self.text('data/other.csv', (self.root/'data/evaluation.csv').read_text().replace('7,X,', '7,Y,'))
        candidate['experiment']['partitions']['evaluation']['source'] = 'data/other.csv'
        self.save('candidate', candidate)
        with self.assertRaisesRegex(ValueError, 'case IDs differ'):
            self.run_variant('candidate')

    def test_same_metric_id_in_different_units_is_not_comparable(self):
        self.baseline()
        candidate = self.candidate(alpha=2)
        candidate['metrics'][0]['unit'] = '%'
        self.save('candidate', candidate)
        with self.assertRaisesRegex(ValueError, 'metric unit differs for score'):
            self.run_variant('candidate')
        self.assertFalse((self.root/'results/registry.json').exists())

    def test_unallowed_actual_parameter_change_is_not_comparable(self):
        self.baseline()
        self.candidate(alpha=2, capacity=11)
        with self.assertRaisesRegex(ValueError, 'parameter change'):
            self.run_variant('candidate')

    def test_fit_and_selection_rows_are_controlled_comparison_inputs(self):
        self.baseline()
        for role, selector in (('fit', {'end': 2}), ('select', {'start': 5})):
            with self.subTest(role=role):
                candidate = self.candidate(alpha=1)
                candidate['experiment']['partitions'][role].update(selector)
                self.save('candidate', candidate)
                with self.assertRaisesRegex(ValueError, 'fit/selection partition differs'):
                    self.run_variant('candidate')
                self.assertFalse((self.root/'results/registry.json').exists())

    def test_equivalent_requested_windows_use_actual_selected_rows(self):
        self.baseline()
        candidate = self.candidate(alpha=1)
        candidate['experiment']['partitions']['fit']['start'] = 0
        self.save('candidate', candidate)
        self.run_variant('candidate')
        self.assertEqual(report(self.root)['status'], 'PASS')

    def test_fit_rows_and_case_ids_cannot_change_at_the_same_shape(self):
        self.baseline()
        for change in ((',B,', ',other,'), ('d2,2', 'd2,20')):
            with self.subTest(change=change):
                candidate = self.candidate(alpha=1)
                self.text('data/other-history.csv', (self.root/'data/history.csv').read_text().replace(*change))
                candidate['experiment']['partitions']['fit']['source'] = 'data/other-history.csv'
                self.save('candidate', candidate)
                with self.assertRaisesRegex(ValueError, 'fit/selection partition differs'):
                    self.run_variant('candidate')

    def test_controlled_partition_names_are_stable_across_variants(self):
        self.baseline()
        candidate = self.candidate(alpha=1)
        partitions = candidate['experiment']['partitions']
        partitions['train'] = partitions.pop('fit')
        args = candidate['experiment']['producer']
        args[args.index('{partition:fit}')] = '{partition:train}'
        self.save('candidate', candidate)
        with self.assertRaisesRegex(ValueError, 'partition names differ'):
            self.run_variant('candidate')

    def test_actual_evaluator_version_must_match(self):
        self.baseline()
        candidate = self.candidate(alpha=2)
        self.text('code/another_evaluator.py', EVALUATOR+'\n# distinct evaluator\n')
        path = candidate['experiment']['validation_spec']
        validation = read(self.root, path)
        validation['script'] = 'code/another_evaluator.py'
        self.put(path, validation)
        with self.assertRaisesRegex(ValueError, 'common evaluator'):
            self.run_variant('candidate')

    def test_evaluation_input_version_matters_with_identical_case_ids(self):
        self.baseline()
        candidate = self.candidate(alpha=2)
        self.text('data/other.csv', (self.root/'data/evaluation.csv').read_text().replace('d6,6', 'd6,60'))
        candidate['experiment']['partitions']['evaluation']['source'] = 'data/other.csv'
        self.save('candidate', candidate)
        with self.assertRaisesRegex(ValueError, 'evaluation partition'):
            self.run_variant('candidate')

    def test_observed_label_does_not_authenticate_truth(self):
        self.spec['experiment']['source_kind'] = 'observed'
        self.save('base', self.spec)
        receipt = self.run_variant()['execution']
        self.assertEqual(receipt['source_authentication'], 'declared_source_only')

    def test_read_only_observed_metric_from_input_remains_legal(self):
        self.put('data/observed.json', {'objective': 4})
        self.spec['inputs'].append('data/observed.json')
        self.spec['metrics'][0]['source'] = 'data/observed.json'
        self.spec['experiment']['source_kind'] = 'observed'
        self.spec['experiment']['producer'][-1] = 'results/unused.json'
        validation = read(self.root, self.spec['experiment']['validation_spec'])
        validation['inputs'][-1] = 'data/observed.json'
        self.put(self.spec['experiment']['validation_spec'], validation)
        self.save('base', self.spec)
        self.run_variant()
        self.assertEqual(report(self.root)['status'], 'PASS')

    def test_metric_source_cannot_remove_protection_of_real_input(self):
        self.put('data/observed.json', {'objective': 4})
        self.spec['inputs'].append('data/observed.json')
        self.spec['metrics'][0]['source'] = 'data/observed.json'
        validation = read(self.root, self.spec['experiment']['validation_spec'])
        validation['inputs'][-1] = 'data/observed.json'
        self.put(self.spec['experiment']['validation_spec'], validation)
        self.save('base', self.spec)
        with self.assertRaisesRegex(ValueError, 'immutable input'):
            self.run_variant()

    def test_producer_failure_does_not_refresh_success(self):
        self.run_variant()
        before = (self.root/'results/registry.json').read_bytes()
        self.text('code/producer.py', 'raise SystemExit(3)\n')
        with self.assertRaisesRegex(ValueError, 'Producer process failed'):
            self.run_variant()
        self.assertEqual((self.root/'results/registry.json').read_bytes(), before)
        self.assertEqual(report(self.root)['status'], 'FAIL')

    def test_input_mutation_has_no_new_success(self):
        self.text('code/producer.py', PRODUCER+"\nPath('data/history.csv').write_text('mutated')\n")
        with self.assertRaisesRegex(ValueError, 'immutable input'):
            self.run_variant()
        self.assertFalse((self.root/'results/registry.json').exists())

    def test_changing_input_output_params_and_code_invalidates_evidence(self):
        self.run_variant()
        for path in ('data/history.csv', 'code/base-params.json', 'code/producer.py', 'results/base.json'):
            with self.subTest(path=path):
                before = (self.root/path).read_bytes()
                try:
                    with (self.root/path).open('ab') as stream:
                        stream.write(b'\n ')
                    self.assertEqual(execution_report(self.root)['status'], 'FAIL')
                finally:
                    (self.root/path).write_bytes(before)

    def make_static(self, spec):
        design = spec['experiment']
        design['time_mode'] = 'static'
        design.pop('decision_at')
        for item in design['partitions'].values():
            for key in ('time_column', 'start', 'end'):
                item.pop(key)

    def test_static_two_variants_need_no_invented_time(self):
        for name in ('history', 'evaluation'):
            text = (self.root/('data/'+name+'.csv')).read_text().splitlines()
            self.text('data/'+name+'.csv', '\n'.join(line.split(',', 1)[1] for line in text)+'\n')
        self.make_static(self.spec)
        self.save('base', self.spec)
        baseline = self.baseline()
        candidate = self.candidate(alpha=2)
        self.make_static(candidate)
        self.save('candidate', candidate)
        self.run_variant('candidate')
        self.assertIsNone(baseline['execution']['decision_at'])
        self.assertNotIn('time_min', baseline['execution']['partitions']['fit'])
        self.assertEqual(report(self.root)['status'], 'PASS')

    def test_temporal_missing_time_cannot_fall_back_to_static(self):
        self.spec['experiment']['partitions']['fit'].pop('time_column')
        self.save('base', self.spec)
        with self.assertRaises(KeyError):
            self.run_variant()
        self.assertFalse((self.root/'results/registry.json').exists())

    def test_same_script_with_different_evaluator_arguments_is_not_comparable(self):
        self.baseline()
        candidate = self.candidate(alpha=2)
        args = candidate['experiment']['evaluator']['argv']
        candidate['experiment']['evaluator']['argv'] = args[2:] + args[:2]
        self.save('candidate', candidate)
        # Both actual evaluator runs can pass while their invocation semantics differ.
        with self.assertRaises(ValueError):
            self.run_variant('candidate')

    def test_evaluator_must_receive_actual_metric_source(self):
        self.spec['experiment']['evaluator']['argv'][-1] = 'results/base.json'
        self.save('base', self.spec)
        with self.assertRaisesRegex(ValueError, 'receive every metric source'):
            self.run_variant()

    def test_evaluator_failed_check_does_not_publish_execution_success(self):
        self.text('code/evaluator.py', EVALUATOR.replace('bool(data) and math.isfinite', 'False and math.isfinite'))
        with self.assertRaisesRegex(ValueError, 'Common evaluator failed'):
            self.run_variant()
        self.assertFalse((self.root/'results/registry.json').exists())

    def test_evaluator_cannot_change_supplied_partition(self):
        self.text('code/evaluator.py', EVALUATOR+"\nPath(a.evaluation).write_text('tampered')\n")
        with self.assertRaisesRegex(ValueError, 'provided partition'):
            self.run_variant()
        self.assertFalse((self.root/'results/registry.json').exists())

    def test_gate_preserves_unverified_and_uses_existing_coverage(self):
        from regression.test_workflow import load_server
        self.run_variant()
        registry = read(self.root, 'results/registry.json')
        registry.pop('execution')
        self.put('results/registry.json', registry)
        self.put('config/result_contract.json', {'schema_version': 1})
        server = load_server(self.root)
        stage = next(item for item in server.STAGES if item['id'] == 'audit')
        decision = server._gate_decision(stage)
        self.assertEqual(decision['status'], 'UNVERIFIED')
        self.assertEqual(decision['reason'], 'result_contract_failed')
        coverage = next(item for item in decision['coverage'] if item['checker'] == 'result_execution')
        self.assertEqual(coverage['status'], 'UNVERIFIED')

    def test_explicit_experiment_without_legacy_switch_still_requires_gate_coverage(self):
        from regression.test_workflow import load_server
        self.run_variant()
        registry = read(self.root, 'results/registry.json')
        registry.pop('execution')
        self.put('results/registry.json', registry)
        server = load_server(self.root)
        stage = next(item for item in server.STAGES if item['id'] == 'audit')
        decision = server._gate_decision(stage)
        self.assertEqual(decision['status'], 'UNVERIFIED')
        self.assertTrue(any(item['checker'] == 'result_execution' for item in decision['coverage']))

    def test_declared_new_protocol_without_registry_is_unverified(self):
        self.put('results/metric-spec.json', self.spec)
        self.assertEqual(report(self.root)['status'], 'UNVERIFIED')

    def test_unknown_version_coverage_does_not_hide_stale_result_failure(self):
        self.run_variant()
        self.spec['experiment']['schema_version'] = 99
        self.save('base', self.spec)
        result = report(self.root)
        self.assertEqual(result['status'], 'FAIL')
        self.assertEqual(result['coverage'][0]['status'], 'UNVERIFIED')

    def test_wrong_number_and_missing_execution_remain_hard_failure(self):
        self.run_variant()
        self.put('results/base.json', {'objective': 999})
        registry = read(self.root, 'results/registry.json')
        registry.pop('execution')
        self.put('results/registry.json', registry)
        result = report(self.root)
        self.assertEqual(result['status'], 'FAIL')
        self.assertEqual(result['coverage'][0]['status'], 'UNVERIFIED')

    def test_candidate_cannot_overwrite_its_comparison_baseline(self):
        self.baseline()
        self.candidate(alpha=2)
        before = (self.root/'results/baseline-registry.json').read_bytes()
        with self.assertRaisesRegex(ValueError, 'distinct baseline'):
            self.run_variant('candidate', registry='results/baseline-registry.json')
        self.assertEqual((self.root/'results/baseline-registry.json').read_bytes(), before)

    def test_boolean_parameter_change_cannot_hide_as_equal_integer(self):
        self.put('code/base-params.json', {'alpha': 1, 'capacity': 1})
        self.baseline()
        self.candidate(alpha=2, capacity=True)
        with self.assertRaisesRegex(ValueError, 'parameter change'):
            self.run_variant('candidate')

    def test_unreadable_executed_spec_does_not_disable_gate_without_switch(self):
        from regression.test_workflow import load_server
        self.run_variant()
        self.text('results/base-metric-spec.json', '{invalid json')
        server = load_server(self.root)
        stage = next(item for item in server.STAGES if item['id'] == 'audit')
        self.assertEqual(server._gate_decision(stage)['status'], 'FAIL')

    def test_large_numeric_time_cannot_round_future_selection_into_history(self):
        self.text('data/history.csv', 'time,case_id,day,value\n9007199254740993,A,d1,1\n')
        design = self.spec['experiment']
        design['decision_at'] = 9007199254740992
        for key in ('fit', 'select'):
            design['partitions'][key].update(start=9007199254740993, end=9007199254740993)
        self.save('base', self.spec)
        with self.assertRaisesRegex(ValueError, 'selection data exceeds'):
            self.run_variant()

    def test_evaluator_metadata_cannot_override_actual_validation(self):
        registry = self.run_variant()
        registry['execution']['evaluator']['sha256'] = 'fake-common-evaluator'
        self.put('results/registry.json', registry)
        self.assertEqual(execution_report(self.root)['status'], 'FAIL')

    def test_replay_time_metadata_cannot_override_declared_execution(self):
        registry = self.run_variant()
        registry['execution']['decision_at'] = 999
        self.put('results/registry.json', registry)
        self.assertEqual(execution_report(self.root)['status'], 'FAIL')

    def test_missing_or_unknown_receipt_is_unverified_in_existing_coverage(self):
        self.put('results/base.json', {'objective': 4})
        build(self.root, 'results/base-metric-spec.json')
        with capture() as rows:
            self.assertEqual(execution_report(self.root)['status'], 'UNVERIFIED')
        self.assertIn(('result_execution', 'result_execution'), rows)
        self.spec['experiment']['schema_version'] = True
        self.save('base', self.spec)
        self.assertEqual(execution_report(self.root)['status'], 'UNVERIFIED')
        with self.assertRaisesRegex(ValueError, 'schema_version'):
            self.run_variant()

    def test_legacy_is_not_applicable(self):
        self.spec.pop('experiment')
        self.save('base', self.spec)
        self.put('results/base.json', {'objective': 4})
        build(self.root, 'results/base-metric-spec.json')
        self.assertEqual(execution_report(self.root)['status'], 'NOT_APPLICABLE')


if __name__ == '__main__':
    unittest.main()
