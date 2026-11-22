# 框架离线回归

在项目根目录使用已安装 FastAPI、uvicorn、python-multipart、httpx 的 Python：

```text
python -m regression --quick
python -m regression --full
python -m regression --workspace -v
```

`--quick` 适合日常改动，覆盖裁决、指纹与文档一致性、数据锁、题目与结果契约等常用边界。
`--full` 等价于原来的 `python -m unittest discover -s regression`，包含真实 XeLaTeX 编译与 atlas 全模板渲染。
加 `-v` 查看测试名，修改单一模块时也可直接用 `python -m unittest regression.test_<模块> -v`。

框架回归执行真实驱动中的逻辑，以临时目录和模拟模型调用隔离测试。需要历史赛题规格、数据包或生成脚本的检查由 `--workspace` 单独运行，须在有对应旧题产物的工作区执行。它们在默认框架回归中标记为跳过。
具体赛题解答代码的测试见 [`solution/`](solution/README.md) 中的命令。

包含正常完成/续跑、**失败与超时转黄灯等人工决策**、裁决冲突、源版本变化、停止与异常、HTTP 状态、实际文件归档和打包行为。这些用例覆盖驱动在干净检出上必须成立的行为，必须全部通过。
