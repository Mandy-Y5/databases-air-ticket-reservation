# Waypoint｜功能清单与现场演示 · Feature inventory and live demo

CSCI-SHU 213 · Databases Project 3

## 核心功能 · Core features

| 角色 / Role | 中文 | English |
|---|---|---|
| 游客 / Visitor | 按出发地、目的地和日期搜索未来航班。地点支持城市或机场代码。结果显示起降时间、票价、状态和余票。搜索三项必填，可点击 View all upcoming flights 清除筛选。查状态必填航班号和起飞或到达日期，航司选填。 | Search future departures by city or airport and date. See times, fare, status and remaining seats. All three search fields are required. View all upcoming flights clears filters. Status requires number and departure or arrival date. Airline is optional. |
| 所有账号 / Accounts | 客户、代理、员工分别注册和登录，进入各自工作台。登出清除会话，再打开个人页面需重新登录。 | Customers, agents and staff register and sign in to role-specific workspaces. Signing out clears the session. Reopening a private page requires signing in again. |
| 客户 / Customer | 为本人购票、取得票号；查看未来、历史或全部行程，按路线和日期筛选。查看过去一年总支出、近六个月逐月支出和自选时段支出。 | Buy a ticket for yourself and receive a ticket number. Filter upcoming, past or all trips by route and date. View annual spending, six monthly totals or a custom period. |
| 代理 / Booking agent | 以邮箱、密码和代理 ID 登录；为已注册客户购买获授权航司的票，查看本人经手的订单。按票价 10% 计算佣金；查看近 30 天或指定期间的佣金总额、平均值和售票数。 | Sign in with email, password and agent ID. Book for registered customers on assigned airlines and view your assisted bookings. Review 10% commission, average commission and ticket count for the last 30 days or a custom period. |
| 代理排名 / Agent’s customer rankings | 查看近六个月购票数前五名客户，以及近一年贡献佣金前五名客户。 | Rank the top five customers by tickets booked in six months and by commission earned in one year. |
| 员工 / Airline staff | 默认查看本航司未来 30 天航班，可切换全部、飞行中或历史航班，按路线和日期筛选。乘客名单显示票号、乘客、购买日期和购票渠道。 | Open the airline’s next 30 days of flights, switch to all, in-air or past flights, and filter by route or date. Open a manifest to see tickets, passengers, purchase dates and booking channels. |
| 管理权限 / Admin | 添加共享机场、本航司飞机及座位数，创建航班，并在创建页查看近期航班。给同航司员工授予 Admin、Operator 或两者；授权注册代理为本航司代订。 | Add airports to the shared directory, add aircraft and seat capacities, and create flights alongside the upcoming schedule. Grant Admin and/or Operator to colleagues at the same airline and assign registered agents. |
| 运营权限 / Operator | 修改本航司航班状态。Admin 和 Operator 为独立权限；新员工默认没有这两项权限，新代理需获航司授权后才能代订。 | Update the airline’s flight status. Admin and Operator are independent staff permissions. New staff start without grants, and new agents need an airline assignment before booking. |

### 员工报表 · Staff reports

| 报表 / Report | 中文 | English |
|---|---|---|
| Sales reports | 查看近月、近年、自选时段的售票数，按月拆分销量；查看选定期间总收入及按起飞日期统计的航班状态分布。 | View monthly, annual and custom-period ticket counts, monthly sales, gross revenue and a flight-status breakdown by departure date. |
| Revenue comparison | 比较近一个月和近一年直购与代理代购收入，用环形图和表格核对金额。 | Compare direct and agent-assisted revenue over the past month and year using doughnut charts and tables. |
| Booking agents | 按近月、近年售票数及近一年佣金分别列出前五名代理。 | See the top five agents by monthly sales, annual sales and annual commission. |
| Frequent travelers | 找出近一年常旅客，保留并列第一；按客户查询其在本航司已完成的行程。 | Identify the most frequent travelers over the past year, including ties. Look up a customer’s completed trips on this airline. |
| Top destinations | 按完成行程的到达城市统计过去三个月和一年的前三名目的地。 | Rank the top three destination cities by completed passenger journeys over three months and one year. |

## 演示准备 · Demo setup

| 中文 | English |
|---|---|
| 按 README 在独立空库依次运行 init-db、seed-demo、seed-planner-demo、check-db，再启动网站。记下 seed-planner-demo 打印的周五。演示日期应在这些航班出发前。 | In a fresh rehearsal database, follow the README and run init-db, seed-demo, seed-planner-demo and check-db in order, then start the app. Record the Friday printed by seed-planner-demo. Demonstrate before these flights depart. |
| 五个必备账号是客户 alice@example.com、bob@example.com，代理 agent@example.com（ID 1001），管理员 admin@ce.example，普通员工 staff@ce.example。密码均为 password123。管理员演示账号同时拥有 Operator 权限。 | The five required accounts are customers alice@example.com and bob@example.com, agent agent@example.com (ID 1001), admin admin@ce.example and staff staff@ce.example. All use password123. The demo admin also holds Operator permission. |
| 候补演示另用种子客户 clara@example.com，密码相同。新演示库中，China Eastern 9703 已售罄，Bob 持票，Alice 已在候补首位。机型试算前让 Clara 退出候补，即可恢复基准人数。 | Use the additional seeded customer clara@example.com with the same password for the waitlist demo. In the fresh scenario, China Eastern 9703 is full, Bob holds its ticket and Alice is first on the list. Have Clara leave afterward to restore the baseline for the capacity preview. |
| 推荐操作顺序为 ③ → ② → ① → ④ → ⑤ → ⑥ → ⑦。③ 会创建 ② 用于比价的航班。老师的注册、权限、购票与超售检查可沿用 12 分钟操作卡。 | Suggested order: ③ → ② → ① → ④ → ⑤ → ⑥ → ⑦. Step ③ creates the alternative used in ②. Use the 12-minute demo card for the instructor’s registration, permission, purchase and overselling checks. |

## 七个新增功能 · Seven additional features

### ① 售罄候补 · Sold-out flight waitlist

| | 中文 | English |
|---|---|---|
| 操作 / Show | Clara 登录，搜索 PVG → JFK 并填写 9703 的起飞日期，找到售罄的 9703。点 **Flight waitlist → Join waitlist**。从 **Overview → My waitlists** 再打开该航班。 | Sign in as Clara, search PVG → JFK on the departure date of 9703 and find sold-out flight 9703. Select **Flight waitlist → Join waitlist**, then reopen the entry from **Overview → My waitlists**. |
| 结果 / Verify | Clara 为第 2 位，Alice 保留第 1 位。重复加入会保留原排位。点 **Leave waitlist** 后，员工在乘客名单页看到 1 人候补，Bob 仍是唯一持票人。 | Clara is second and Alice keeps first place. Rejoining keeps the original position. Select **Leave waitlist**. Staff now see one traveler waiting and Bob still holds the only ticket. |

### ② 替代航班比价 · Alternative departures and fare comparison

| | 中文 | English |
|---|---|---|
| 操作 / Show | 先完成③。客户在售罄的 9703 航班卡片点 **Find alternatives**，找到 9705，查看出发时间、剩余座位和价差，再点 **Select**。 | Complete ③ first. As a customer, select **Find alternatives** on sold-out flight 9703. Find 9705, compare its departure, remaining seats and fare difference, then choose **Select**. |
| 结果 / Verify | 9705 的票价为 400 美元，比 9703 的 350 美元贵 50 美元，能进入购票确认页。比较窗口为原出发时间起 72 小时，要求起降机场相同且有余票；代理仅能选择授权航司。 | Flight 9705 costs USD 400, USD 50 above the original USD 350, and opens the booking confirmation. Results use the same airport pair, available seats and a 72-hour departure window. Agents see their assigned airlines only. |

### ③ 飞机排班冲突 · Aircraft scheduling conflicts

| | 中文 | English |
|---|---|---|
| 操作 / Show | Admin 在 **Flight operations** 查看 9703 的起降时间。进入 **Create flight**，输入未使用的编号 9705、飞机 98、PVG → JFK、票价 400、Upcoming，并先照抄 9703 的起降时间。提交后，将起飞和到达都顺延一天，再提交。 | As Admin, read flight 9703’s times in **Flight operations**. In **Create flight**, enter unused number 9705, aircraft 98, PVG → JFK, fare 400 and Upcoming. Submit with the same times as 9703, then move both times one day later and submit again. |
| 结果 / Verify | 第一次提示飞机与 9703 冲突。第二次保存成功，9705 可用于②。检查同航司的同一架飞机；上一班抵达时可开始下一班。重复排练请换未使用的航班号，并选空闲时段。 | The first attempt identifies flight 9703 as the conflict. The second saves 9705 for demo ②. Scheduling is checked per airline and aircraft. Adjacent intervals are allowed. For another rehearsal use an unused flight number and a free time slot. |

### ④ 航班状态履历 · Flight status history

| | 中文 | English |
|---|---|---|
| 操作 / Show | 使用有 Operator 权限的 admin@ce.example，在 **Flight operations** 把 9703 从 **Upcoming** 改为 **Delayed**。打开乘客名单，查看 **Status history**，再保存相同状态。 | As admin@ce.example, which holds Operator permission, change 9703 from **Upcoming** to **Delayed** in **Flight operations**. Open its manifest, inspect **Status history**, and save the same status again. |
| 结果 / Verify | 履历显示旧状态、新状态、操作人和 UTC 时间。重复保存相同状态只保留一次变更。代码审查可展示 schema.sql 中的 record_flight_status 触发器。 | The history shows the previous and new status, operator and UTC timestamp. Saving the same status leaves one transition. For code review, show the record_flight_status trigger in schema.sql. |

### ⑤ 周末盲盒目的地 · Weekend roulette

| | 中文 | English |
|---|---|---|
| 操作 / Show | Alice 在首页打开 **Weekend roulette**。输入 PVG、准备环节记录的周五、周日 22:00 UTC 前返回、总预算 800 美元。点 **Find trips**，再点 **Reveal trip**。结果顺序会打乱，必要时展开另一张卡。 | As Alice, open **Weekend roulette**. Enter PVG, the Friday recorded during setup, Sunday 22:00 UTC and a USD 800 budget. Select **Find trips**, then **Reveal trip**. Results are shuffled, so open another card if needed. |
| 结果 / Verify | 示例组合 9701/9702 揭晓纽约往返，总价 750 美元，停留 32 小时。系统检查两程余票。将预算降至 749 美元，该组合消失。两程分别确认购买。 | The 9701/9702 pair reveals a New York round trip for USD 750 with 32 hours at the destination. Both legs must have seats. Lower the budget to USD 749 and this pair disappears. Each leg has its own booking confirmation. |

### ⑥ 延误影响预览 · Connection impact preview

| | 中文 | English |
|---|---|---|
| 操作 / Show | 普通员工 staff@ce.example 打开本航司 **9703 → 乘客名单 → Preview connection impact**。先输入 0，再输入 90 分钟，两次点击 **Preview delay**。 | As staff@ce.example, open the manifest for flight **9703 → Preview connection impact**. Enter 0 and then 90 minutes, selecting **Preview delay** each time. |
| 结果 / Verify | 一名旅客原有 110 分钟转机，预计延误后只剩 20 分钟，低于演示阈值 60 分钟；受影响人数由 0 变为 1。计算使用到达后 24 小时内的下一段已订行程，并核对转机机场。页面展示汇总，试算保留原时刻表。 | One traveler’s transfer falls from 110 to 20 minutes. The count below the 60-minute demo threshold rises from zero to one. The calculation checks the next booked segment within 24 hours and the connecting airport. The preview shows aggregate counts and preserves the published schedule. |

### ⑦ 候补扩容试算 · Aircraft capacity preview

| | 中文 | English |
|---|---|---|
| 操作 / Show | 保持 9703 只有 Alice 一人候补。Admin 在其乘客名单点 **Compare aircraft capacity**，先选当前飞机 98，再选飞机 99，并点 **Compare capacity**。 | Keep Alice as the only traveler waiting for 9703. As Admin, open **Compare aircraft capacity** from its manifest. Compare current aircraft 98 with candidate 99 using **Compare capacity**. |
| 结果 / Verify | 飞机 98 的 1 个座位已售出，可容纳候补 0 人。飞机 99 有 6 座，在该时段空闲，可容纳候补 1 人，预计剩余 0 人。返回原航班，仍是飞机 98、已售 1 张、候补 1 人。试算也检查排班冲突及已售票数是否超过候选机容量。 | Aircraft 98 has one seat already sold and can fit zero additional travelers. Aircraft 99 has six seats and is free during the interval. It could fit the one waiting traveler, leaving zero. Return to the original flight to verify aircraft 98, one sale and one waitlist entry. The preview also checks schedule conflicts and capacity against existing sales. |

## 界面、数据与验证 · Interface, data and verification

| 中文 | English |
|---|---|
| 首页采用航线插画，三个工作台统一使用磨砂玻璃按钮。标题使用 Bricolage Grotesque，正文使用 DM Sans。柱状图和环形图配有数据表；外网不可用时可加载项目内的 Chart.js。 | The homepage uses a route illustration. All three workspaces share frosted buttons. Headings use Bricolage Grotesque and interface text uses DM Sans. Bar and doughnut charts have matching tables and a bundled Chart.js fallback. |
| 服务器每次核验角色、权限和航司范围；写操作使用 CSRF 校验，参数化查询使用服务器端预处理。 | The server verifies role, permissions and airline scope. Writes use CSRF protection, and parameterized queries use server-side prepared statements. |
| 购票事务锁定库存，重新检查航班状态、时间、余票与代理授权。并发抢最后一席最多成功一笔，失败操作回滚。 | A booking transaction locks inventory and rechecks status, departure, capacity and agent authorization. Concurrent requests for the last seat can produce only one sale. Failed writes roll back. |
| 使用老师 Part 2 的 11 张核心表，兼容调整见结构对照文档。支持旧数据迁移、旧航班号映射、代理身份核对、完整性检查、演示数据初始化。 | The database uses the professor’s 11 core tables with documented compatibility adjustments. Tools cover legacy migration, flight-number mapping, agent identity resolution, integrity checks and demo data initialization. |
| 最近一次应用回归在 MySQL 和 MariaDB 各通过 62 项测试。提交材料含源码、文件说明、用例及 SQL、测试记录、贡献表和演示资料。 | The latest application regression run passed 62 tests on each of MySQL and MariaDB. Submission materials include source code, file descriptions, use cases and SQL, test records, contributions and rehearsal materials. |

[安装与启动 / Setup](../README.md) · [课堂操作卡 / Timed rehearsal](DECEMBER_DEMO_ZH.md) · [用例与查询 / Use cases and SQL](../USE_CASES.md) · [结构对照 / Schema alignment](OFFICIAL_SCHEMA_ALIGNMENT.md)

## Additional account controls / 补充账号安全演示

| 中文 | English |
|---|---|
| 注册时两次密码必须一致。Show / Hide 切换可见性。 | Registration requires matching passwords. Toggle visibility with Show / Hide. |
| 换邮箱重复使用相同签发地和护照号，数据库拒绝。 | A unique index rejects duplicate issuing-country and passport-number pairs. |
| 连续输错五次后暂停该身份账号登录五分钟。 | Five consecutive failed attempts trigger a five-minute account cooldown. |
| 忘记密码使用本机模拟邮箱。最新链接 15 分钟内一次有效，重置后旧会话失效。 | The protected local inbox simulates delivery. Only the newest link works once within 15 minutes. Reset invalidates earlier sessions. |

## 购票边界 / Booking checks

Alice 买 901。趁还有一席，再买同一班，应提示 “You already have a ticket for this flight.” 用独立隐私窗口登录代理 agent@example.com（ID 1001），替 Alice 重试，应提示 “Your customer already has a ticket for this flight.”

普通窗口退出 Alice，登录 clara@example.com（password123），打开 901 确认页，先不提交。隐私窗口代理替 bob@example.com 买最后一席，佣金增加 60 美元。回到 Clara 的旧页提交，应显示 sold out。名单只有 Alice 和 Bob。

管理员另选空闲飞机创建 903，PVG → LHR，与 901 同日 10:00–16:00 UTC，620 美元。Alice 已买 901 后尝试买 903。弹窗列出 901 和时间。Go back 不出票。要实演 Book anyway，请在收入展示后操作，成功后两张票都保留。

We block duplicate tickets for the same passenger across both booking channels. A different flight with overlapping times triggers a warning. We check availability again before issuing the ticket.

已取消航班不参与时间比较。首尾相接不提醒，不检查最短转机时间。代理只看获授权航司的冲突详情。

## 代理授权列表 / Authorized Airlines

以 agent@example.com（ID 1001）登录，打开 Overview。统计卡片下方的 Authorized Airlines 在初始演示库中只列出 China Eastern。管理员新增授权后刷新此页即可看到变化。未授权的代理会看到申请授权的提示。

The dashboard lists the airlines that have authorized this agent. We load the list from booking_agent_work_for and check authorization again at checkout.

## 航班分类与状态历史 / Flight categories

Customer 和 Agent 打开 My flights，Staff 打开 Flight operations。三种身份都可以切换 Upcoming、In progress、Past flights、Cancelled 和 All。客户看自己的票，代理看自己经手的票，员工看本航司。员工默认只看未来 30 天，其他分类可单独按日期筛选。

用 Operator 打开 All，选一班独立练习航班，记下原状态。改为 Cancelled 后检查它只在 Cancelled 和 All 中出现，再恢复原状态。不要取消用于候补和收入演示的 901。演示自动更新时，可用空闲飞机新建一班两分钟后起飞、再过两分钟抵达的短时测试航班。分别在计划起飞和抵达后刷新，查看 In progress、Past flights 和乘客名单下方的 Status history。若中途未访问，系统直接补到当前状态。

按 UTC 计划时间模拟。打开或刷新业务页面时，Upcoming 和 Delayed 在计划起飞时转为 In progress，到达时转为 Arrived。系统没有实时航班数据，延误标签不会自动推迟时间。已取消航班保持取消。历史中的 Automatic (UTC) 表示系统更新，时间是实际写入时间。In progress 为空也可能完全正常。

All three roles use the same flight categories. On refresh, the demo advances flights using scheduled UTC times. Cancelled flights stay cancelled. The history distinguishes automatic changes from operator updates.

## 返回与比价 / Navigation and fare comparison

从搜索结果或候补页进入 Find alternatives。上方显示原航班，下方逐班比较时间、余票和相对原票价的差额。没有可选航班时可更改搜索条件。使用左上角返回不会退出候补。

The return link follows recent pages in the same tab and restores search filters. A directly opened detail page provides a link to a relevant parent page. Returning never submits a purchase or changes a waitlist entry.
