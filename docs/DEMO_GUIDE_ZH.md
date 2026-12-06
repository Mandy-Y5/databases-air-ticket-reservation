# 现场演示脚本：三类用户完整验收

12 月课堂验收请使用 [12 分钟操作卡](DECEMBER_DEMO_ZH.md)。以下为课前完整排练。

目标：先证明必需功能和权限，再解释实现。完整排练约 20–30 分钟；老师限制时间时先做购票、代理限制、员工权限和报表。老师临时指定的测试优先于这份固定流程。

## 开场 30 秒

可以说：“这是基于 Flask 和 MySQL 的机票预订系统，有客户、代理、员工三类角色。数据库现在以老师正式 Part 2 的十一张核心表为依据，ticket 与 purchases 分开。为保留旧数据，未知历史购买日期保持 NULL，并明确记录所有兼容性修改。”

## 演示前准备

1. 先启动 MySQL 和网页，确认数据库检查通过。现场电脑不要休眠、不要临时更新依赖。
2. 正式演示用独立且新初始化的演示数据库。README 有新库初始化和 seed-demo 步骤。不要在现有非空库重跑脚本。
3. 当前正式结构的独立网页验收副本在 5002，已有两笔新订单和航班 900；5001 使用保留原数据的正式结构库。重复演示应使用新编号，或新建独立空库初始化，不能清空已有库。旧 5004 属于历史版本，不作为当前验收入口。
4. 5001 是原演示版；5003 是原始作业数据版。原始航班已过期，因此不适合演示未来订票。端口间切换后如会话失效，重新登录。
5. 准备源码、FILES.md、USE_CASES.md、schema.sql。确保课程要求的截止时间、提交位置、演示预约和 AI 使用规则已自行确认。
6. 图表优先使用 CDN；外网不可用时自动加载本地副本，字体使用系统回退。正式展示前确认图表能加载。

## 账号速查

以下种子账号密码均为 password123：

- 客户：alice@example.com、bob@example.com。
- 已分配代理：agent@example.com，ID 1001，仅 China Eastern。
- 未分配代理：newagent@example.com，ID 1003。
- Admin + Operator：admin@ce.example。
- 仅 Operator：operator@ce.example。
- 无管理权限员工：staff@ce.example。
- 其他航司管理员：admin@wa.example。

qa.customer@example.com、qa.agent@example.com、qa_staff 是十月历史验收账号，不在当前 fresh seed-demo 中。现场应新建自己的虚构账号验证注册与授权。

## 第一幕：公共页面（1–2 分钟）

1. 未登录，搜索 Shanghai → JFK；再把 Shanghai 改成 PVG，说明城市和机场都可以。
2. 指定演示库 101 的出发日期，确认仅出现该日结果。日期应读取现场数据，不能一直使用这次的 2026-11-29。
3. Flight status 输入 200 和其出发/到达日，展示状态。
4. 展示三类注册入口。时间充裕时创建全新的客户、代理和员工；使用虚构资料，不要输入真实护照信息。新用户名和 ID 要避开已有账号。

## 第二幕：客户（3–4 分钟）

1. Alice 登录，指出默认 Upcoming；切换 Past/All，并展示日期或路线筛选。
2. 搜索并购买一个还有座位的未来航班。观察成功消息和新 ticket_id；到 My flights 找到这张票。
3. 打开 My spending：默认过去一年总额、最近六个月分月数据；再选择自定义日期范围。
4. 若重新排练的新库中 103 只有 1 席：让 Clara 先打开确认页，另一位未持票客户买下最后一席，Clara 再提交应提示 sold out。说明判断发生在后端。
5. 直接打开 /staff/permissions，应出现 403；点击 Log out，展示 goodbye。

## 第三幕：代理（3–4 分钟）

1. 用 agent@example.com / 1001 登录。可以先输入错误 ID，展示登录失败，再改为正确值。
2. 查看代理 My flights，说明只包含由该代理购买的票。
3. 为已注册的 Bob 购买 China Eastern 的 101。一张 695 美元机票的佣金是 69.50。
4. My commission 显示近 30 天总额、平均值和票数；选自定义日期。
5. Top customers 展示半年购票数和一年佣金两种排名。
6. 尝试购买 Waypoint Air 的 201，提交后应 403。解释能搜索公共航班，不代表有权代订。
7. 可换未分配代理，证明它不能购买任何航司的票。退出。

## 第四幕：员工管理（5–7 分钟）

1. Admin 登录。默认航班页应是未来 30 天未出发列表；切换 In progress、Past flights、Cancelled、All 和自定义路线/日期。
2. 点击 101 的乘客名单。尝试另一个航司的名单应被拒绝。
3. Add airplane 输入新编号、容量，确认完整本航司机队。
4. Add airport 新增机场名和城市，确认目录中出现。机场是共享目录，由 Admin 添加。
5. Create flight 选择本航司飞机、新机场、未来出发时间、较晚到达时间、票价。表单下方应列出未来 30 天的航班。
6. 创建成功后新航班出现在默认列表。初次演示可用 901；已存在时改用新的不超过 10 字符编号。使用现场未来日期。
7. 更新状态为 Delayed，核对成功提示和公共状态查询。
8. Grant permissions 给同航司的新员工授予 Operator。新员工此前无权限，授权后能改状态但不能创建航班或继续授权。
9. Agent access 分配新注册代理到本航司。该代理此前无权订票，分配后可以为客户代订。

## 第五幕：员工报表（2–3 分钟）

- Booking agents：近月/近年售票 Top 5 和近年佣金 Top 5。
- Frequent travelers：过去一年常客及指定客户在本航司的已完成行程。
- Sales reports：月/年/自定义日期售票总数，分月数据。
- Revenue comparison：近月/近年直接与代理销售收入。
- Top destinations：过去三个月/一年 Top 3 城市。
- 明确说明购票日期统计与行程到达日期统计的区别；原始未知购票日期不进入前者。

## 最有说服力的联动演示

管理员新增飞机和机场 → 创建未来航班 → 给新代理分配航司 → 新代理为新客户买票 → 客户登录看到该票 → 代理看到票价 10% 佣金 → 员工乘客名单和销售数据随之变化。

历史十月联动结果是 600 美元票价对应 60 美元佣金。当前正式结构新增浏览器验证：Alice 买 101，代理为 Bob 买 102，员工创建 900 并改状态；54 项回归继续覆盖注册、授权和联动边界。

## 收尾和遇到问题时怎么说

可以说：“这些功能既有正常路径，也验证了错误密码、权限不足、跨航司、售罄和并发最后一席等情况。具体查询在 USE_CASES.md，权限和事务集中在 auth.py、services.py、db.py。”

如果老师问到不确定的细节，不要编造。说“我按文档中的这个口径实现，我可以打开对应查询解释；如果老师测试要求另一个口径，需要调整这一条查询”。如果网页报错，先看明确的错误提示、日期、角色和数据库配置，不要当场清空库。演示后退出所有账号。

## 正式结构特别演示

可以让老师查看 ticket 与 purchases 分离，以及预创建未售 ticket 的复用；未售票不减少余票。现场按需要展示 schema.sql、purchase_details 视图及服务器 PREPARE 测试。新的航班号必须为正整数，例如 901；不要在创建表单输入字母前缀。

## 购票边界 / Booking checks

Alice 买 901。趁还有一席，再买同一班，应提示 “You already have a ticket for this flight.” 用独立隐私窗口登录代理 agent@example.com（ID 1001），替 Alice 重试，应提示 “Your customer already has a ticket for this flight.”

普通窗口退出 Alice，登录 clara@example.com（password123），打开 901 确认页，先不提交。隐私窗口代理替 bob@example.com 买最后一席，佣金增加 60 美元。回到 Clara 的旧页提交，应显示 sold out。名单只有 Alice 和 Bob。

管理员另选空闲飞机创建 903，PVG → LHR，与 901 同日 10:00–16:00 UTC，620 美元。Alice 已买 901 后尝试买 903。弹窗列出 901 和时间。Go back 不出票。要实演 Book anyway，请在收入展示后操作，成功后两张票都保留。

We block duplicate tickets for the same passenger across both booking channels. A different flight with overlapping times triggers a warning. We check availability again before issuing the ticket.

已取消航班不参与时间比较。首尾相接不提醒，不检查最短转机时间。代理只看获授权航司的冲突详情。
