> **Superseded（2026-12-03）**：Windows 可用性结论已由 [2026-12-03 MQDH Windows 可用实验版](2026-12-03-mqdh-windows-usable.md) 取代；本记录仅保留当日的历史发行事实。

# MQDH Windows x86_64 瀹為獙鎬у垎鍙戣褰曪紙2026-12-02锛?

Date: 2026-12-02.
鎬ц川锛?*缁勪欢鐙珛 experimental 鍒嗗彂**锛涗笉鏄牴浠撳凡鎺ュ彈鑼冨洿锛屼篃涓嶆敼鍙?MQDH 鐨?
Linux supported 鐘舵€併€?

## 1. 缁勪欢鍙戣浜嬪疄

- 缁勪欢锛歚cflmy/marqdo-app-harness`锛圡QDH锛?
- 鐗堟湰锛歚0.1.0-beta.1`锛堢粍浠剁増鏈級
- 瀹為獙 tag锛歚mqdh-win-experimental-2026-12-02`锛?*涓嶅尮閰?* `mqdh-v<version>`锛?
  鍥犳涓嶈繘鍏ュ簲鐢ㄥ唴鏇存柊鍊欓€夛級
- Release锛?https://git.cflmy.cn/cflmy/marqdo-app-harness/releases/tag/mqdh-win-experimental-2026-12-02>
- 鏋勫缓婧愭彁浜わ細`6b970439f52eb1a956fb70a4207f33048ef064c5`锛堝垎鏀?
  `codex/windows-distribution`锛汸R
  [marqdo-app-harness#24](https://git.cflmy.cn/cflmy/marqdo-app-harness/pulls/24)锛?
- 褰掓。锛歚marqdo-harness-0.1.0-beta.1-x86_64-pc-windows-msvc.tar.gz`锛?
  684,093,946 bytes锛宻ha256
  `c647e13e5e4658facbc9c064c41b4b845fdf78121be38f786f8dfddb9da9bb9d`
- 鍙戣璇佹嵁璧勪骇锛歚mqdh-release.json`銆乣release-evidence.json`銆乣package-evidence.json`
- 缁勪欢璇佹嵁璁板綍锛?
  [docs/mqdh/evidence/2026-12-02-windows-experimental.md](https://git.cflmy.cn/cflmy/marqdo-app-harness/src/branch/codex/windows-distribution/docs/mqdh/evidence/2026-12-02-windows-experimental.md)

## 2. 鐪熷疄鏈満楠岃瘉锛圵indows 11 x64锛屽紑鍙戞満锛?

```text
pnpm run build                                  -> 10/10 gates PASS
node --test .../platform|release|install-root   -> 10 passed / 0 failed
tar -xzf <archive> -> install.ps1               -> installed 0.1.0-beta.1 (6b970439f52e)
<prefix>\bin\mqdh.cmd --version                 -> mqdh 0.1.0-beta.1
<prefix>\bin\mqdh.cmd doctor --json             -> schema=marqdo.mqdh.doctor,
                                                   target=x86_64-pc-windows-msvc,
                                                   supported=true, node=v24.22.3
<prefix>\bin\mqdh.cmd --dump-config             -> PASS锛?371 琛?mqdh profile锛?
渚挎惡 mqdh.cmd --version                          -> PASS
```

褰掓。鐢辩粍浠朵粨鐨?`scripts/package-windows.ps1` 鐢熸垚锛氱敓浜т緷璧?hoisted銆佸幓闄?
workspace 閾炬帴鍐滃満銆佸唴缃?Node 24銆佸畨瑁呰剼鏈笌鐗堟湰鎸囬拡锛沇indows profile 閾炬帴浣跨敤
junction锛堟櫘閫氳处鎴锋棤闇€ Developer Mode锛夈€?

## 3. 涓庢牴浠撴帴鍙楄寖鍥寸殑鍏崇郴

- 鏍逛粨 [`docs/RELEASE-POLICY.md`](../RELEASE-POLICY.md) 涓?
  `docs/release-acceptance/mqdh-linux-x86_64-0.1.0-beta.1.json` 鎺ュ彈鐨?MQDH
  鑼冨洿浠嶆槸 **Linux x86_64**锛沇indows 鍦ㄨ璁板綍涓繚鎸?`UNVERIFIED`/涓嶆帹鑽愩€?
- 鏈疄楠屽垎鍙?*涓嶈繘鍏?* `/data/current.json` 鎺ㄨ崘/蹇収锛屼笉浣滀负瀹樼綉鏅€氫笅杞芥帹鑽愶紱
  瀹樼綉濡傞渶灞曠ず瀹為獙鍖猴紝蹇呴』鏄庣‘ experimental 涓斾笉娣峰叆 supported 骞冲彴閫夋嫨銆?
- 鏍逛粨鎺ュ彈 Windows 闇€瑕侊細鍘熺敓 Windows CI lane銆佸畨瑁?鍚姩/鏍稿績璺緞鐪熷疄楠屾敹銆?
  绛惧悕绛栫暐涓庢挙鍥炴紨缁冿紱鍒版湡鍓嶇户缁敱
  [marqdo-app-harness#2](https://git.cflmy.cn/cflmy/marqdo-app-harness/issues/2)
  涓?[marqdo#90](https://git.cflmy.cn/cflmy/marqdo/issues/90)锛圡6锛夎窡韪€?

## 4. 鏄庣‘杈圭晫

- 鏈鍚嶏紱SHA256 鍙瘉鏄庡畬鏁存€с€?
- 鏃犲師鐢?Windows CI lane锛涙瀯寤轰笌鍐峰畨瑁呰瘉鎹潵鑷淮鎶よ€呭紑鍙戞満銆?
- 搴旂敤鍐?Windows 鑷姩鏇存柊鏈獙璇侊紱鏇存柊鏂瑰紡涓烘墜鍔ㄤ笅杞藉苟杩愯 `install.ps1`銆?
- 鐪熷疄妯″瀷 E2E銆佺浜屽彴骞插噣 Windows 涓绘満銆佹祻瑙堝櫒宸ヤ綔鍙版埅鍥鹃獙鏀舵湭鎵ц銆?
- 涓嶈鐩?涓嶆敼鍐欏凡鍙戝竷璧勪骇锛涘悗缁増鏈娇鐢ㄦ柊鐨勪笉鍙彉 tag銆?

## 5. 涓庡钩琛屽伐浣滅殑杈圭晫

鍚屼竴鏃ユ湡鐨?MQDH Linux Beta锛坄mqdh-v0.1.0-beta.1`锛屾牴鎺ュ彈璁板綍
`docs/release-acceptance/mqdh-linux-x86_64-0.1.0-beta.1.json`锛夌敱鐙珛鐨勫彂琛岄摼璺?
璐熻矗锛涙湰璁板綍鍙ˉ鍏?Windows 瀹為獙鍒嗗彂浜嬪疄锛屼笉澶嶅埗鍏舵暟鎹€佷笉鏀瑰彉鍏舵帴鍙楃粨鏋溿€?

## 6. 鍙戣鍒嗗眰锛堝榻?marqdo#96锛?

鎸?[marqdo#96](https://git.cflmy.cn/cflmy/marqdo/issues/96) 鐨勭粍浠剁嫭绔嬪彂琛屽師鍒欙細

- 鏈鍙湪 `marqdo-app-harness` 鏈粨鏋勫缓 Product artifact锛圢ode 杩愯鏃?+ 搴旂敤
  璧勬簮 + 鎵撳寘/瀹夎鍣級锛?*鏈噸鏂扮紪璇?* CLI/Worker/Stdlib/Ext锛屼篃鏈Е鍙戞垨绛夊緟
  鍏跺畠缁勪欢/鏍圭敓鎬佸叏閲忓彂甯冦€?
- MQDH 杩愯鏃讹紙CLI `v3.0.0-rc.7` + Bundle 0.3.0锛変粛鏄嫭绔嬪埗鍝侊紝鐢辩敤鎴风‘璁ゅ悗缁?
  `mqdh bootstrap` 浠庡畼鏂?Release 瀹夎锛汳QDH 缁勪欢鐗堟湰涓嶆帹瀵艰繍琛屾椂鐗堟湰銆?
- 鏈疄楠屽寘鏄?*缁勪欢鍙戣浜嬪疄**锛屼笉鏄牴鎺ㄨ崘缁勫悎锛屼篃涓嶆槸鈥滃熀纭€瀹夎缁勫悎
  锛圖istribution Artifact锛夆€濄€傚熀纭€瀹夎缁勫悎鐨勭嫭绔嬭韩浠戒笌瑁呴厤鍏ュ彛鐢?#96 M3
  纭锛沇indows 濡傞渶杩涘叆璇ョ粍鍚堬紝闇€鍗曠嫭鎺ュ彈锛屼笉鑳芥部鐢ㄦ湰瀹為獙鍖呫€?
- 鍚庣画 Windows 淇/鏂版瀯寤哄彧浜х敓鏂扮殑涓嶅彲鍙?MQDH 缁勪欢鐗堟湰涓?tag锛屼笉瑕佹眰 CLI銆?
  Stdlib Bundle 鎴栧叾瀹冪粍浠跺悓姝ユ敼鐗堛€?
