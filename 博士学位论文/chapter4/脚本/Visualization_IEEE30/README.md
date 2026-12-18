# IEEE 30 第4章图件脚本

本目录保存 IEEE 30 单算例图件脚本。脚本读取既有结果生成图，**不运行仿真或优化**。

## 图与脚本

- 图1：已保存为 `图片/ch4_原稿绘图/Figure1_原示意图中文标注.png`；未保留从原稿重新提取的脚本。
- 图2：`Figure2_拓扑素材.py`。使用 `data/figure2_assets/IEEE_30bus_original_clarity_enhanced.png`。
- 图3、4、7：`Figure3_原脚本单算例.py`、`Visualization_Core.py`。
- 图5：`Figure5_原脚本单算例.py`。
- 图6：`Figure6_原脚本单算例.py`。

运行时设置 `MPLCONFIGDIR=/tmp/mpl`，在工作区根目录执行单个脚本。图片输出至 `图片/ch4_原稿绘图/`。

`Visualization_Core.py` 读取：

- `结果/IEEE30_DCOPF/ieee30_selected_run.json.xz`
- `结果/IEEE30_DCOPF_Pareto/selection_results.json`
- `data/IEEE30/case30.m`

其中 `ieee30_selected_run.json.xz` 为无损压缩结果，不要与其他评估时域混用。运行重生成脚本会覆盖同名当前图件；请先确认愿意替换。
