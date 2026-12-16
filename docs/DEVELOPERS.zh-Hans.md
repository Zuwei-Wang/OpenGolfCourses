# Open Golf Courses · 中文接入指南

[English](../DEVELOPERS.md)


下载 ZIP 并解压，用 manifest.json 检查格式版本和文件摘要。需要完整资料和待补充数据时读 catalog.json 或 catalog.sqlite。只需要完整评级计分卡时读 rated.json。开发者可自行搭建服务，无需向本站发送用户位置或查询请求。

SQLite 的 clubs 表按国家、行政区、城市、名称和坐标建立索引。payload 是单家球场的完整 JSON。对比 clubs.json 的 id 和 sha256 即可找出新增、修改和移除的记录。建议先在临时目录校验新版本，再切换数据库，保留上一版本便于回退。个人成绩和用户编辑请另行保存。

球场坐标和邮编中心点务必区分。mapPoint.precision 为 postcode 时只能展示近似位置，不能把它当作球场入口。逐洞码数中的 null、空让杆顺序和缺失评级都不能自行填零。九洞和分段评级不可套用到十八洞。

同一发球台可有多个评级组别。按路线内的发球台 ID 存储，保留原名和颜色。标准颜色的多语言显示名称见 tee-labels.json。

复用时请阅读 DATA-LICENSE.md，保留来源、许可声明及地名和邮编数据的第三方署名。
