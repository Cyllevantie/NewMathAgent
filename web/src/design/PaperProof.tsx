import { uiKey, useSessionUi } from "../hooks/useSessionUi";

const checks = ["底图", "图例", "徽章", "公式", "字体", "裁切"];
const empty: string[] = [];

export function PaperProof({ readerId, version }: { readerId: string; version: string }) {
  const [checked, setChecked] = useSessionUi(uiKey("proof", readerId, version), empty);
  return (
    <details className="proof">
      <summary>终稿核对　{checked.length} / {checks.length}</summary>
      <div className="proof-row">{checks.map((item) => (
        <label key={item}>
          <input type="checkbox" checked={checked.includes(item)} onChange={(event) => {
            const completed = event.currentTarget.checked;
            setChecked((previous) => completed ? [...previous, item] : previous.filter((value) => value !== item));
          }} />
          {item}
        </label>
      ))}</div>
    </details>
  );
}
