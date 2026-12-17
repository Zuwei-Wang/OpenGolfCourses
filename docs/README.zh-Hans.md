# Open Golf Courses · 简体中文

[English](../README.md) · [JSON Schema](../schema/catalog.json) · [CC BY 4.0](../DATA-LICENSE.md)

从 [data](../data) 直接读取球场 JSON。每家俱乐部的 `club.json` 保存地址、来源和复核日期，同一目录下每条路线各有一份记分卡。发球台可单独覆盖标准杆和让杆顺序。未知距离为 `null`，邮编中心点仅供估算。

源文件的 `reviewed` 记录实际核实日期。应用可通过 [club_updates.py](../scripts/club_updates.py) 获取主分支上该球场的最新变更日期 `updatedAt`（UTC，精确到天）。同一天内的变更通过 ETag 区分。

按[英文说明](../README.md#validate-and-inspect-coverage)准备 Python 3.13 环境。运行 `python catalog.py` 查看各国的球场、路线、完整评级和定位统计，运行 `python -m unittest discover` 执行测试。网站和多格式下载包已停止构建。

[贡献指南](CONTRIBUTING.zh-Hans.md) · [数据条款](DATA-LICENSE.zh-Hans.md)
