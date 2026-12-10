# 隔离作图夹具

题型为二维覆盖交集与给定时间序列，不采用有限体积结构，也不提供该题参考图。

使用项目配置的解释器运行：

```text
python -m lib.visualization.trial prepare --workspace <独立空目录>
python -m lib.visualization.trial run --workspace <该目录>
```

准备器使用真实的save_claims/save_data写入小数组、CLAIMS、DATA_MANIFEST、④v2数据锁及DATA_FREEZE，并冻结与题面一致的v2 PROBLEM_CONTRACT、FIGURE_TASKS和RESULTS_REPORT，生成后的目录是完整数据工作区；不依赖外部临时试跑目录。

默认run只验证实际run_stage的⑦→⑧调用边界，替换模型runner；输出明确为stage_boundary_only，不代表图面或审美验收通过。

真实无参考试跑显式使用prepare的--with-tools生成不含凭据、论文或运行状态的工具快照，再使用run --live。本机local配置不拷贝，试跑runtime只记录当前解释器，不沿用原工作区交付目录。模型档案从config/model_profile.json读取，缺失时使用config/model_profile.json.example；档案中的provider.apiKeyEnv指定凭据变量名，默认是ZCODE_API_KEY，凭据通过项目.env或调用进程环境提供。安装位置需要覆盖时可在.env设置WEBDRIVER_ZCODE。真实模式使用ZCode edit模式，至多调用⑦、⑧各一次。每阶段调用的墙钟上限为600秒，由驱动看门狗收尾。完成后核正式⑧裁决并停止，不调用生产start/redo接口。model_stage_calls记录阶段调用数，model_api_calls不估算真实请求数。试跑不打印凭据。输入哈希在阶段前后核对，工作目录隔离由试跑器负责，进程的文件访问边界由执行环境负责。
