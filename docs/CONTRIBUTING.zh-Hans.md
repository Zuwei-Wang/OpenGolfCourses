# Open Golf Courses · 中文指南

[English](../CONTRIBUTING.md)

1. 在 [data](../data) 中按名称、别名、地址和邮编查重。通过 [GitHub Issue](https://github.com/Zuwei-Wang/OpenGolfCourses/issues/new/choose) 提交线索时，写明俱乐部和路线编号、发球台、组别、洞号、修改前后的数值、单位、日期及公开来源。请勿上传计分卡扫描件或个人信息。
2. 提交 PR 前阅读 [AGENTS.md](../AGENTS.md)，从最新的 main 新建分支，直接修改相关 JSON。保留稳定编号，核对洞序、单位和评级组别，更新来源、复核日期和许可依据。未知距离填 null，未知让杆顺序或评级使用空数组。
3. 按 [README](../README.md#validate-and-inspect-coverage) 运行验证与测试，说明统计变化和剩余缺口。维护者在云端检查通过并解决评审意见后合并。
4. 原创代码采用 MIT 许可，数据库贡献中你有权许可的部分采用 CC BY 4.0。授权不明确时只提供来源链接供复核。
