# 同组协作与本地运行

## 仓库访问

仓库：https://github.com/Mandy-Y5/databases-air-ticket-reservation 。保持私有，由仓库所有者按同学的准确 GitHub 用户名发送协作者邀请，建议使用 Write 权限。对方接受邀请后才能查看和提交。转发私有仓库链接本身不会给对方访问权限。

2026-11-26 已邀请 tc4574（Terry），并通过 GitHub API 确认已接受、拥有可推送代码的协作者权限。后续权限状态以 GitHub 为准。

## 同学在自己电脑上运行

1. 接受邀请，安装 Git、Python 3 和 MySQL 8（或兼容 MariaDB）。克隆仓库；每个人使用自己的本地数据库，不连接 Mandy 电脑里的数据库目录。

```sh
git clone https://github.com/Mandy-Y5/databases-air-ticket-reservation.git
cd databases-air-ticket-reservation
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

2. 在本机 MySQL 创建新的空数据库 waypoint_team，并给自己的本地数据库账号读写权限。设置当前终端环境变量；以下密码必须换成自己的，不能直接原样使用。

```sh
export DB_HOST=127.0.0.1
export DB_PORT=3306
export DB_NAME=waypoint_team
export DB_USER=你的本地数据库账号
export DB_PASSWORD='你的本地数据库密码'
python -m flask --app app init-db
python -m flask --app app seed-demo
python -m flask --app app check-db
python app.py
```

首次空库才执行 init-db 和 seed-demo；后续启动仅设置连接变量并运行 app.py。项目不自动读取 .env.example。Windows 的环境配置方式见 README。数据库凭据放在本机环境中，不提交真实密码或 .env。

3. 浏览器打开 http://127.0.0.1:5001/。这个地址指向浏览器所在电脑，不是公网网址；同学不能凭这个链接连接 Mandy 的本机服务。克隆源码后在本机运行即可共同开发，GitHub 本身不会运行 Flask/MySQL。

4. 初次 seed-demo 按执行当天生成未来航班。已有旧数据库的航班可能已经过期，应由员工创建新未来航班；不要为了让首页有航班而清空原库。原始 Project 2 数据请另用空数据库配合 seed-project2，不能和 seed-demo 混用。

## 提交改动

- 开始前先同步 main；每个功能建自己的分支，避免两人同时直接修改同一份主分支。
- 完成后提交该功能相关文件，推送自己的分支并开 Pull Request。另一位成员查看改动和验证结果，再合并。
- 涉及 schema.sql 的修改，要附数据库迁移说明，不要要求队友直接删除已有数据。
- 不提交本地 MySQL 数据目录、虚拟环境、运行时 session-secret 或真实个人信息。
- 测试会重建专门的 waypoint_test 前缀数据库，绝对不要把它配置成保存作业或演示记录的库。

测试示例（须先创建独立空库 waypoint_test_team，并给测试账号访问权限）：

```sh
export TEST_DB_NAME=waypoint_test_team
python -m pytest tests -q -p no:cacheprovider
```

## 分工与老师要求

以下仅是待两人确认的工作计划，不代表已完成的贡献：

- Mandy：解释已有模型、梳理需求与验收用例；与同学一起复核数据和数据库查询。
- 同学 tc4574（Terry）：先完成本地运行，独立走通三种角色，提出并实现经双方确认的改进；与 Mandy 一起复核前后端逻辑。
- 双方：分别阅读所有核心模块，互相审核改动，共同准备演示和代码解释。不要只按“一个人只前端、另一个人只后端”来替代老师要求的整体理解。

实际开始协作后，在贡献记录填写：姓名/用户名、实际完成的功能或测试、对应提交或 PR、日期。提交前按实际情况完善课程要求的两人工作计划和互评。保留既有 AI 协助的真实说明，不替同学编造此前的工作。
