# 正式机群安装与验收

## 准备签名发布

1. 将设备登记到组织的 MDM，启用 FileVault 并托管恢复密钥。通过 MDM 安装批准的 UU 远程、向日葵等工具，配置远程访问、SSH 和 macOS 隐私权限。
2. 在受控发布环境生成 `agent.sh.sig`，使用组织的离线发布密钥对 `agent.sh` 的内容执行 SHA-256 签名。由 MDM 分发可信本地发布目录，内部包含 `install.sh`、`agent.sh` 和 `agent.sh.sig`。
3. 通过独立的设备管理配置把签名公钥放到 `/Library/Managed Preferences/Macyun/release-public.pem`，设为 `root` 所有、权限 `0644`。妥善保存签名私钥。

## 登记与升级

登录后台「代理设置」，完成动态码复核后为设备序列号生成一次性登记密钥。在受信任的发布目录中运行 `sudo /bin/bash ./install.sh https://macyun.top`。首次安装时，在终端提示中输入登记密钥。安装器校验本地签名和版本，再安装代理与 LaunchDaemon。

代理在后台完成初始化后由运维核验硬件、FileVault、代理连通性和远程访问。曾交付过的设备还需核验 MDM 或现场擦除凭据。审核后将合格设备设为「空闲」。升级使用 MDM 分批下发新版签名制品，保留已登记设备的配置。

## 真机验收

- 冷启动后检查 FileVault 的受控解锁流程，确认代理重新上线和远程工具恢复。
- 用受控终端验证 UU 设备 ID、连接密码及 SSH 权限，确认租户账户保持标准用户权限。
- 在后台锁定远程，确认已有会话退出、旧凭据失效。代理离线时验证独立接入网关可阻断租户访问。
- 解锁时验证新凭据生效，其他租户和运维人员的权限保持正确。
- 留存擦除凭据后测试设备重新登记和人工上架。在隔离环境确认签名不匹配、重复登记、跨序列号登记与未经批准的旧版本均被拒绝。

## 本地诊断

后台可查看设备心跳与诊断输出。先按组织规则脱敏，再把相关部分提供给运维人员。直接在 Mac 上检查时，可使用以下命令。

```sh
sudo /bin/bash "/Library/Application Support/Macyun/agent.sh" status
sudo /bin/bash "/Library/Application Support/Macyun/agent.sh" probe
tail -f /Library/Logs/macyun-agent.log
```
