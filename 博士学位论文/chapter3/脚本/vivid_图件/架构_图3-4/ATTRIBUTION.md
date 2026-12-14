# 图3-4来源与重建说明

## 当前图件
- 入口：`制作被动观测机制与流程图.py`，使用Pillow绘制设备参数卡片、虚线信息关联及图例。
- 完整设备底图采用用户提供的 `data/figure2_assets/图3-2_用户提供机制底图.png`，保持原始比例，不裁切；素材原始权利不因排版改变，论文发表前由作者确认授权。
- 上部为冷端监测和控制设备及参数；下部为网端监测和控制设备及参数，网端标题置于设备框下方。
- 蓝色虚线对应冷端信息传输，绿色虚线对应网端信息传输；每类设备单独连至底图的相应设备或区域，补水与集水池采用分支关联。网端走线采用错层折线，避免相互交叉。
- 圆点为设备关联点，并非实际仪表安装位置；信息关联示意不规定实际通信拓扑或接口方向。
- 图示呈现典型工程监控范围，不意味着所有测点均为所有场站标配，也不表示相关控制功能均已在本章实现。本章信息程序的实际输入与单向回放边界见正文3.5.1—3.5.4。
- 常规网厂功率指令与反馈接口客观存在；本章未建立的是冷端风险驱动的跨域预测协调，不是声称实际厂网完全信息隔离。
- PNG为4400×3940像素、300dpi；Word按14.5cm宽、原比例嵌入。
- 中文使用宋体SimSun，英文、数字、单位及数学符号使用Times New Roman；所有文字均为黑色，按正文14.5 cm插图宽度统一换算为10.5 pt（五号）。在五号字号下收紧设备框高度与留白，部分设备名与参数分行，网端虚线仍采用无交叉的错层走线。

## 工程资料依据
- 张玉、邵睿、李凌（2018）：https://jns.usst.edu.cn/html/2018/5/20180504.htm
- DL/T 1210—2013公开转载文本：https://www.bzxz.net/bzxz/158056.html （用于核对接口与测试要求，不据此认定最新标准有效状态）
- GE Energy，GENe software suite：https://www.gevernova.com/electrification/sites/default/files/resources/products/brochures/uos/genesoftwaresuite.pdf
- Emerson（2019）：https://www.emersonautomationexperts.com/2019/asset-management/cooling-tower-solutions/
- 美国能源部冷却塔管理：https://www.energy.gov/cmei/femp/best-management-practice-10-cooling-tower-management

## 重建
默认输出至项目正式图片目录；可通过 `CHAPTER3_FIGURE_OUTPUT_DIR` 指定临时核对目录。图件不依赖外部绘图技能仓库，不运行仿真。

保留PNG兼容路径 `图3-4_信息层闭环结构_300dpi.png`；文件名中的“闭环”不表示本章信息模型存在反馈控制，实际含义以正文图题和建模边界为准。

统一文字实现为`../data/学术图文字.py`（中文宋体索引0，英文Times New Roman），字体文件位于`data/fonts/`。线条、边框、色带及设备底图保留原配色。
