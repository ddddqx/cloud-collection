# ☁️ 云朵收集馆 · Cloud Collection

一个优雅的云朵照片收集网站——记录、分类、欣赏你遇见的每一朵云。**多人共享版**：任何人都可以上传云朵照片，一起丰富收集馆！

## ✨ 功能

- **📸 收集云朵** — 通过链接或本地上传收录云朵照片
- **🏷️ 云朵分类** — 积云 / 层云 / 卷云 / 雨云 / 其他
- **🔍 分类筛选** — 按类型浏览你的云朵收藏
- **🖼️ 大图查看** — 点击照片 Lightbox 欣赏细节，支持键盘左右切换
- **🔒 管理员删除** — 只有知道密码的管理员可以删除照片
- **📱 响应式设计** — 手机、平板、桌面都完美适配

---

## 🚀 部署到 Railway（免费、固定网址）

最快的方式是部署到 [Railway](https://railway.com)，获得一个**固定公网网址**，发给朋友就能用。

### 第一步：准备代码

```bash
# 进入项目目录
cd cloud-collection

# 确保有这些文件：
# server.py, requirements.txt, Procfile, railway.json, index.html, css/, js/
```

### 第二步：上传到 GitHub

```bash
# 在 GitHub 创建一个新仓库（不需要初始化 README）
git init
git add .
git commit -m "init: 云朵收集馆"
git branch -M main
git remote add origin https://github.com/你的用户名/cloud-collection.git
git push -u origin main
```

### 第三步：在 Railway 部署

1. 打开 [Railway](https://railway.com) 并登录（支持 GitHub 账号）
2. 点击 **New Project** → **Deploy from GitHub repo**
3. 选择你刚推送的仓库
4. Railway 会自动检测到 `Procfile` 和 `requirements.txt`，开始构建
5. 构建成功后，添加 **PostgreSQL** 数据库：
   - 点击你的项目 → **New** → **Database** → **Add PostgreSQL**
   - Railway 会自动设置 `DATABASE_URL` 环境变量
6. 等待部署完成，点击 **Generate Domain** 获取公网网址

### 第四步：修改管理员密码（可选）

在 Railway 项目 Dashboard 的 **Variables** 中添加环境变量：

| 变量名 | 值 | 说明 |
|--------|-----|------|
| `ADMIN_PASSWORD` | `你的密码` | 删除照片时使用的管理员密码 |

默认密码是 `cloudadmin`。

### ✅ 完成！

把生成的网址（如 `https://cloud-collection.up.railway.app`）发给朋友们，大家就能一起上传云朵照片了！

---

## 🛠️ 本地开发

```bash
# 1. 安装依赖
pip install -r requirements.txt

# 2. 启动服务器（本地使用 JSON 文件存储）
python server.py

# 3. 打开浏览器访问
open http://localhost:8080
```

本地模式使用 `photos.json` 文件存储数据，部署到 Railway 后自动使用 PostgreSQL。

## 📁 项目结构

```
cloud-collection/
├── index.html        # 主页面
├── server.py         # Flask 后端（双模式：JSON / PostgreSQL）
├── requirements.txt  # Python 依赖
├── Procfile          # Railway 启动配置
├── railway.json      # Railway 构建配置
├── .gitignore
├── css/
│   └── style.css     # 样式文件
├── js/
│   └── app.js        # 前端逻辑
└── README.md
```

## ☁️ 云朵分类指南

| 类型 | 特征 | 示例 |
|------|------|------|
| 积云 (Cumulus) | 蓬松、棉絮状，底部平整 | 晴天的白云朵朵 |
| 层云 (Stratus) | 均匀覆盖天空，似雾非雾 | 阴天的灰白天空 |
| 卷云 (Cirrus) | 纤细如羽毛或丝缕 | 高空中的冰晶云 |
| 雨云 (Nimbus) | 厚重、深灰色，携带降水 | 暴雨前的乌云 |
| 其他 | 火烧云、夜光云、透镜云等 | 特殊形态的云 |

---

<p align="center">☁️ 仰望天空，收集美好 ☁️</p>
