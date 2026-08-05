# Heart Rate Discord Presence

[English](README.md) | [简体中文](README.zh-CN.md) | **日本語**

ローカルの Discord デスクトップクライアントを通じて、リアルタイムの
心拍数を Discord Rich Presence に表示する Windows デスクトップアプリです。

現在の PySide6 アプリは、標準 BLE の直接入力、手動デバッグ入力、および
任意の VRCUtil/HeartRate2OSC 互換経路をサポートします。Discord のユーザー
Token、ユーザーログインの自動化、手動の「カスタムステータス」の変更は
行いません。

> 開発状況：開発中です。ソース版と自動テストは動作しますが、現在の
> PyInstaller パッケージは署名されていないテストビルドであり、安定版の
> 一般公開リリースではありません。

## 機能

- Windows 11 を参考にした PySide6 UI。ライト、ダーク、システムテーマ対応。
- 実行中に簡体字中国語、英語、日本語を切り替え可能。
- Discord 出力言語は UI に追従、または個別に設定可能。
- 標準 BLE Heart Rate Service。Xiaomi Smart Band 10 NFC で検証済み。
- ローカル UDP 経由の VRCUtil/HeartRate2OSC 入力。
- VRCUtil、本アプリ、VRChat を共存させる透過 OSC リレー。
- `0–300` BPM のスライダーとテキスト入力を持つ手動デバッグ画面。
- Discord への自動接続、入力元の状態表示、一時停止・再開。
- Discord、VRCUtil、実機を必要としない Mock Mode。
- 安全な設定フォールバックとユーザー別のローテーションログ。
- コアロジック、Provider、UI、Discord アダプターを個別にテスト可能。

## データフロー

BLE 直接接続モード：

```text
心拍数デバイス
-> HeartRateProvider
-> HeartRateService
-> DiscordPresenceClient
-> ローカル Discord デスクトップクライアント
```

VRCUtil 共存モード：

```text
Xiaomi Smart Band 10
-> VRCUtil / HeartRate2OSC
-> UDP 127.0.0.1:9011
-> Heart Rate Discord Presence
   -> Discord Rich Presence
   -> VRChat の UDP 127.0.0.1:9000 へ透過 OSC リレー
```

この共存経路は、実機、VRCUtil、Discord、および起動中の VRChat を使用して
手動検証済みです。

## スクリーンショット

> プレースホルダー：安定版リリース前に、現在の PySide6 メイン画面の画像へ
> 置き換えてください。

## 動作要件

- Windows 10 または Windows 11
- Python 3.11 以降
- Real Mode では Discord デスクトップクライアント
- BLE 直接接続モードでは Bluetooth ハードウェア
- 互換モードを使う場合のみ VRCUtil と HeartRate2OSC

Discord 出力に VRChat は必要ありません。

## ソースからのインストールと実行

```powershell
git clone https://github.com/resnowh/heart-rate-discord-presence.git
cd heart-rate-discord-presence
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pip install -e ".[qt,ble]"
.\scripts\run_qt_app.ps1
```

PySide6 アプリは、選択された Provider と Discord 出力を自動的に開始します。
メインボタンで Discord 出力を一時停止しても、デバイス監視は継続します。

UI 移行期間中は、従来の Tkinter 手動入力アプリも利用できます。

```powershell
.\scripts\run_dev.ps1
```

## 設定

ユーザー設定の保存先：

```text
<アプリのフォルダー>\data\config.json
```

サンプルから設定を作成：

```powershell
$ConfigDir = Join-Path (Get-Location) "data"
New-Item -ItemType Directory -Force -Path $ConfigDir
Copy-Item .\config.example.json (Join-Path $ConfigDir "config.json")
```

安全な初期値：

```json
{
  "discord_client_id": "",
  "mock_mode": true,
  "minimum_bpm": 0,
  "maximum_bpm": 300,
  "clear_presence_on_exit": true,
  "language": "auto",
  "discord_output_language": "follow_ui",
  "theme": "system",
  "selected_provider": "ble-standard",
  "osc_compatibility_enabled": false,
  "osc_listen_host": "127.0.0.1",
  "osc_listen_port": 9011,
  "osc_relay_enabled": true,
  "osc_relay_host": "127.0.0.1",
  "osc_relay_port": 9000,
  "osc_value_path": "/avatar/parameters/hrs/value",
  "osc_connection_path": "/avatar/parameters/hrs/connection"
}
```

設定が無効または破損している場合、安全な初期値へ戻り、警告を記録します。
ローカルの `config.json` は Git の対象外です。

## Discord Application ID

Real Mode では Discord Application ID（Client ID）を使用します。これは
パスワードではなく、Discord アカウントへのアクセス権も与えません。

正式リリースと現在のソースには共通の公開公式 Application ID を同梱し、
一般ユーザーは変更できません。Discord がなくても Mock Mode でテストできます。

開発者は現在のプロセスだけで別の数字 ID をテストできます。

```powershell
.\.venv\Scripts\python.exe -m heart_rate_presence.ui_qt.application --developer-mode
```

Developer 設定では公式 ID と現在の ID を表示し、一時 ID の適用と公式 ID
への復元ができます。一時 ID は `config.json` に保存されません。
`build_identity.py` の公式 ID が未設定または無効な場合、正式リリースビルドは
停止します。

このプロジェクトのどこにも Discord ユーザー Token を入力しないでください。

Discord の画像アセットは任意です。画像がなくても Presence は動作します。

## 入力元モード

### BLE 直接接続

設定：

```json
{
  "selected_provider": "ble-standard"
}
```

現在は標準 Bluetooth Heart Rate Service を使用し、Xiaomi Smart Band 10
NFC で検証済みです。通常、1 台の BLE デバイスを同時に利用できるアプリは
1 つだけです。BLE 直接接続を使う場合は VRCUtil を終了し、共存が必要な
場合は次の互換モードを使用してください。

### VRCUtil / HeartRate2OSC 互換モード

このモードは明示的に有効化する必要があります。本アプリが VRCUtil の設定を
自動変更することはありません。

設定：

```json
{
  "selected_provider": "osc-heart-rate2osc",
  "osc_compatibility_enabled": true,
  "osc_listen_host": "127.0.0.1",
  "osc_listen_port": 9011,
  "osc_relay_enabled": true,
  "osc_relay_host": "127.0.0.1",
  "osc_relay_port": 9000,
  "osc_value_path": "/avatar/parameters/hrs/value",
  "osc_connection_path": "/avatar/parameters/hrs/connection"
}
```

次に VRCUtil のグローバル OSC **Send** ポートを `9000` から `9011` に
手動で変更します。本アプリは `9011` で HeartRate2OSC を受信し、すべての
元 OSC データグラムを VRChat の `9000` へ転送します。

互換アプリが起動していない状態で VRChat が VRCUtil を直接受信する必要が
ある場合は、VRCUtil の Send ポートを `9000` に戻してください。

PySide6 の設定ページでは、Provider、Mock モード、UI 言語、Discord 言語、
テーマを保存して実行中に切り替えられます。言語とテーマはプレビューして
キャンセルできます。構成、起動、保存に失敗した場合は、以前の設定とランタイム
を復元します。OSC ページでは HeartRate2OSC の受信ポート、元パケットの転送、
VRChat 転送ポートを設定できます。

BLE 直接接続の設定では、最大 8 秒の手動スキャンを 1 回実行でき、途中で
停止できます。スキャン中も現在の接続は維持されます。検出したバンドは、
選択して **適用** が成功した後にだけ切り替わります。設定には生の Bluetooth
アドレスではなく、プライバシーに配慮した識別子のダイジェストを保存します。

メイン画面を閉じると、既定ではシステムトレイへ最小化され、心拍数の監視と
Discord 出力は継続します。初回は説明を表示し、次回から非表示にできます。
「アプリの動作」設定で説明を再表示するか、閉じると終了する動作へ変更できます。
トレイアイコンをダブルクリックすると画面を復元し、「終了」で安全に終了します。

### 手動デバッグ

PySide6 メイン画面の **Manual Debug** ボタンを使用します。別画面には
スライダーとテキスト入力があり、初期値は `80 BPM` です。手動値を一時的に
Discord へ出力している間も、実デバイスの監視はバックグラウンドで継続します。
画面を閉じると、最新の有効なデバイス状態へ戻ります。

手動デバッグ値は心拍履歴や統計には使用しません。

## 言語

現在の対応言語：

- English
- 简体中文
- 日本語

PySide6 ウィンドウの地球ボタンから UI 言語を切り替えられます。Discord
出力は初期設定で UI に追従し、個別設定も可能です。

リポジトリの README も同じ言語で管理します。

- [English](README.md)
- [简体中文](README.zh-CN.md)
- [日本語](README.ja.md)

## Mock Mode

Mock Mode は Discord に接続せず、送信予定だった Presence を記録して表示
します。

```json
{
  "discord_client_id": "",
  "mock_mode": true
}
```

`mock_mode` が `false` でも Application ID が空の場合は、安全に Mock Mode
へフォールバックします。

## ログとローカルデータ

```text
設定：
<アプリのフォルダー>\data\config.json

ログ：
<アプリのフォルダー>\logs\heart-rate-presence.log
```

初回起動時に `%APPDATA%\HeartRateDiscordPresence` が見つかると、旧データを
移行するか新しい設定を使用するか選択します。成功後、旧フォルダーは Windows
のごみ箱へ移動します。失敗した場合はポータブル側を復元し、旧フォルダーを
そのまま残します。

Discord Token、アカウントデータベース、クラウドサービスは使用しません。

## テスト

自動テストに実際の Discord、BLE デバイス、VRCUtil、VRChat は不要です。

```powershell
.\scripts\test.ps1
```

個別に実行する場合：

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
```

現在のテスト数は 141 件です。手動受け入れ手順は
[docs/TEST_PLAN.md](docs/TEST_PLAN.md) を参照してください。

## Windows テストパッケージのビルド

現在の PySide6 `onedir` パッケージ：

```powershell
.\scripts\build_qt_onedir.ps1 -Clean
```

出力：

```text
dist\HeartRateDiscordPresence-Qt-Test\
└─ HeartRateDiscordPresence-Qt-Test.exe
```

ディレクトリ全体を一緒に保持してください。EXE は隣接する `_internal`
ディレクトリに依存します。テストビルドはコード署名されていないため、
Windows が「不明な発行元」と表示する場合があります。

従来の Tkinter 1 ファイルビルド：

```powershell
.\scripts\build_windows.ps1 -Clean
```

## トラブルシューティング

### Mock Mode と表示されるのはなぜですか？

`mock_mode` が有効、または Discord Application ID が空です。設定を更新して
アプリを再起動してください。

### Discord が起動していない場合は？

接続は安全に失敗します。GUI はクラッシュせず、切断状態を表示します。

### Discord に Presence が表示されない場合は？

次を確認してください。

- Discord デスクトップクライアントが起動している
- Application ID が有効
- Discord で現在のアクティビティ表示が許可されている
- アプリのログに RPC 接続エラーがない

詳細は [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) を参照してください。

### Discord 出力に VRChat や VRCUtil は必要ですか？

不要です。BLE 直接接続、手動デバッグ、Mock Mode は VRChat と VRCUtil
から独立しています。VRCUtil は任意の互換 Provider です。

## 次のマイルストーン

次のリリースではアプリ本体を優先します。メインウィンドウ内の PySide6
設定センター、BLE デバイス選択の保存、入力元・Mock・OSC のトランザクション
切り替え、アプリディレクトリ内の `data` と `logs`、Windows x64
ポータブル ZIP を実装します。

これは承認済みの計画であり、現在提供済みの動作ではありません。現在の
ビルドは上記の設定パスを引き続き使用します。自動更新の設計調査は完了して
いますが、設定可能なポータブル版が完成するまで実装を停止します。

## プロジェクト文書

- [製品要件](docs/PRODUCT_REQUIREMENTS.md)
- [アーキテクチャ](docs/ARCHITECTURE.md)
- [開発計画](docs/DEVELOPMENT_PLAN.md)
- [設定可能なポータブル MVP](docs/CONFIGURABLE_PORTABLE_MVP.md)
- [テスト計画](docs/TEST_PLAN.md)
- [PySide6 移行](docs/PYSIDE6_MIGRATION.md)
- [VRCUtil 統合](docs/VRCUTIL_INTEGRATION.md)
- [トラブルシューティング](docs/TROUBLESHOOTING.md)
- [現在の TODO](docs/TODO.md)
- [文書言語の管理方針](docs/DOCUMENTATION_POLICY.md)

これらの技術文書は、現在英語版を基準として管理しています。

## 既知の制限

- 現在の OSC ページではループバックアドレスと OSC パスを固定し、受信・転送
  ポートと転送の有効化のみを設定できます。
- 現在の PyInstaller 出力はテストパッケージで、署名済みインストーラーでは
  ありません。
- BLE 直接接続は現在 Xiaomi Smart Band 10 NFC でのみ検証済みです。
- 心拍警告、履歴統計、医療警告の文面は今後の作業です。

本アプリはユーザー入力またはデバイスの心拍数を表示するもので、医療機器では
なく、診断を提供しません。

## ライセンス

[MIT](LICENSE)
