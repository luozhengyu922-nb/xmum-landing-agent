# XMUM Landing Agent（留学生落地 Agent）v1.7

帮新来的 XMUM 国际生，按正确顺序、在截止日期前办完落地手续。

## 网页版（推荐）
```
pip install -r requirements.txt
streamlit run app.py
```
浏览器会自动打开 http://localhost:8501 。关闭：在 cmd 里按 Ctrl+C。

## 命令行版
```
pip install openai
setx DEEPSEEK_API_KEY "你的key"      （只需一次，之后重开窗口生效）
cd xmum-landing-agent
python agent.py
```
演示"假装今天是某一天"（看截止提醒效果）：
```
set AGENT_TODAY=2026-12-16
python agent.py
```

## 文件结构
| 文件 | 作用 |
|---|---|
| `app.py` | 网页界面：问助手 / 我的路线（可点完成）/ 校园指南 / 办公室，四个标签页 + 侧栏进度 |
| `.streamlit/config.toml` | 深色主题（深蓝 + 台灯暖橙），开启静态文件 |
| `static/hero.mp4` | 整页背景动画（删掉这个文件就变成纯深蓝背景）。素材出处：（在这里记下下载链接） |
| `requirements.txt` | 需要安装的库 |
| `agent.py` | Agent 循环 + 工具说明 + 系统提示（大脑） |
| `tools.py` | 10 个工具函数（手）：档案、个人清单、进度、截止提醒、指南、写邮件 |
| `knowledge/tasks.json` | 核心落地事项（深层）：步骤、材料、依赖、截止规则、官方来源 |
| `knowledge/guides.json` | 生活指南 + 部门邮箱（浅层） |
| `tests/test_tools.py` | 15 个自动测试：`python -m unittest discover tests -v` |
| `data/` | 运行后自动生成：你的进度和邮件草稿（不要上传到网上） |

## 设计要点（答辩可讲）
- **依赖排序**：拓扑排序保证"先体检才能交护照、拿到学生准证才能开银行卡"
- **截止计算**：按工作日计算（到校后 1 个工作日报到、7 个工作日体检；开学后 7 个工作日交学费；签证到期前 90 天提醒续签）
- **资料分层**：官方资料 / 学生经验 / 社区攻略（大马口袋），Agent 回答时会说明来源
- **只用官方来源**：每个事项都附官方链接；不确定的标 `verify:`，Agent 会提醒向 ISAO 确认
- **每个用户数据独立**：网页版每个浏览器会话各自保存进度，不会看到别人的数据
- **隐私**：不存护照号/学号，检测到长数字会拒绝保存；不登录任何学校系统
- **不替你发邮件**：只生成草稿，由学生自己确认发送

## 待办（作者）
- [ ] 保险（医保覆盖范围、校外看病报销）
- [ ] 新生行李清单（可选）
- [ ] 核实 `verify:` 项：护照是报到当天交还是之后交；续签材料格式
- [ ] 马来西亚公共假期还没算进工作日
- [x] 网页界面（Streamlit）
- [ ] 部署上线（Streamlit Community Cloud / Hugging Face Spaces）
