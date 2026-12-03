# JZG043A 独立产测服务

目标 `47.109.184.90:8687`。旧业务仍使用8686。本次只新增独立服务，**不改现有 TCP 入口、部署脚本、数据库、Web/API，不替换旧服务，也未实际部署**。继续使用已有 Git 推送工具上传此分支；产测服务的启动单独操作。

## 1. 本地验证

在 `server` 根目录执行，无第三方包依赖：

```powershell
python -m unittest discover -s backend/tests -p test_factory_tcp.py
python -m backend.app.factory_tcp_server
```

另开终端执行 `python scripts/factory_health.py`，应显示 `3/3 OK`。不要在已被占用的端口启动。

## 2. 传送代码、检查端口

继续用原来的工具提交/推送 Git 分支。服务器端在原目录 `/opt/tracker` 检查分支并拉取：

```bash
cd /opt/tracker
git status --short
git branch --show-current
git pull --ff-only
python3 -m unittest discover -s backend/tests -p test_factory_tcp.py
sudo ss -lntp 'sport = :8687'
```

**如果8687已被其他程序占用，到这里停止。** 不关闭旧服务；另选端口必须同步改产测固件 `factory_config.lua`。不能把“旧服务连接成功”当作产测回显成功。

## 3. 仅在端口已空闲后启动独立服务

服务器已有 `tracker` 服务用户时，手工安装新增 unit：

```bash
cd /opt/tracker
sudo install -o root -g root -m 0644 deploy/tracker-factory.service /etc/systemd/system/tracker-factory.service
sudo systemctl daemon-reload
sudo systemctl start tracker-factory
sudo systemctl status tracker-factory --no-pager
python3 scripts/factory_health.py
sudo journalctl -u tracker-factory -f
```

先不启用开机自启动，产测结束执行 `sudo systemctl stop tracker-factory`。首次安装及后续更新也可以用新增的 `bash scripts/deploy_factory.sh`，沿用原 Git 拉取+systemd 部署方式，仅处理 tracker-factory。**不要为了更新产测服务运行旧 deploy.sh**（旧脚本会更新业务数据库并重启旧服务）。现有推送工具不变，只是此独立服务部署目标不同。

安全组/防火墙增加允许测试卡访问 **TCP 8687**，无需改变8686；物联网卡白名单包含 `47.109.184.90`。四张卡周转，不录入手机号或解除绑定；建议留一张在参考板上验证环境。

可选 `/opt/tracker/.factory.env` 配置 `FACTORY_TCP_HOST`、`FACTORY_TCP_PORT`、`FACTORY_TCP_TIMEOUT`（1–60秒，默认10）、`FACTORY_MAX_CLIENTS`（1–500，默认32）。无需业务 `.env`、PostgreSQL 或任何鉴权码。

## 4. FT1 测试协议

TCP ASCII 一行一条，LF结尾：`FT1|15位IMEI|会话ID|序号|测试载荷\n`。

- 会话ID为网页新测试生成的UUID，允许16–48位字母/数字/连字符。
- 序号依次1、2、3；载荷为 `0123456789abcdef` 重复16次。
- 验证格式、内容、同连接身份和顺序后原字节回显；设备逐字节比对。
- 支持拆包/粘包，单行最大1024字节；默认读写超时10s，第三条完成关闭。
- 不接受任意内容回显、固件或业务位置数据；限并发，非法连接关闭。
- IMEI不是认证凭据。通过仅证明实际蜂窝TCP双向收发，不证明手机号归属、TLS/SM4或正式JT808业务。

网页报告在工位电脑自动归档，本服务仅写 journal 日志；旧后台地图不会出现产测轨迹。临时公网服务仍应限制来源网络并在产测结束后停止。
