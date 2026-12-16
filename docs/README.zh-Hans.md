# Open Golf Courses · 简体中文

[English](../README.md)

[浏览网站](https://opengolfcourses.airelane.com) · [数据许可说明](DATA-LICENSE.zh-Hans.md) · [Agent 贡献规范](../AGENTS.md)


下载支持全库、国家、行政区、城市、球场、路线以及发球台和评定组别。开发者可下载含待补充记录的[完整数据包](https://opengolfcourses.airelane.com/packages/open-golf-courses-v1.zip)，按[接入指南](DEVELOPERS.zh-Hans.md)在本机使用或自建服务。

计分卡可选择路线和评级组别，下载 .swingcourse 文件后在 SwingPlus 打开。未补齐的数据按缺失处理。

打开「地图与附近」，可点击地图选点或使用设备定位，按直线距离和半径筛选。橙色邮编中心点为近似位置，可单独排除。设备定位在浏览器内计算，底图服务会收到当前视野的瓦片请求。

目录按国家、行政区、城市或城镇、球场、路线组织。台湾、香港、澳门归在中国目录下。英国按英格兰、苏格兰、威尔士和北爱尔兰划分，原郡或地方行政区保存在 district。地名中的城市由地址整理，部分使用村镇或岛屿名称，欢迎对照原地址纠错。

每家球场维护一个 club.json，每条路线维护一个独立 JSON。编号长期保持不变。提交前核对来源、复核日期和再分发许可。公开仓库包含待补录数据，请勿加入内部备注。缺少距离填 null，缺少让杆顺序填空数组，评级或组别缺失时不要推算。网站展示全部球场。任一已收录路线或发球台缺少数据时，球场会标记为「待补充」。下载仅包含资料完整的已评级发球台。

按[英文版命令](../README.md#build-and-verify)构建并测试。只提交源文件，切勿提交 dist 或下载产物。合并到 main 后，GitHub Actions 自动校验、构建、回读全部导出文件并发布到 Cloudflare Pages。网页支持预填 GitHub Issue 和保存本机草稿。详见[贡献指南](CONTRIBUTING.zh-Hans.md)。原创软件采用 [MIT](../LICENSE)，项目自有数据库采用 [CC BY 4.0](../DATA-LICENSE.md)。
