# Academic Research Skills for Claude Code

[![Version](https://img.shields.io/badge/version-v3.24.7-blue)](https://github.com/Imbad0202/academic-research-skills/releases/tag/v3.24.7)
[![DOI](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.20696614-blue)](https://doi.org/10.5281/zenodo.20696614)
[![License: CC BY-NC 4.0](https://img.shields.io/badge/license-CC%20BY--NC%204.0-lightgrey)](https://creativecommons.org/licenses/by-nc/4.0/)
[![Sponsor](https://img.shields.io/badge/sponsor-Buy%20Me%20a%20Coffee-orange?logo=buy-me-a-coffee)](https://buymeacoffee.com/crucify020v)

[English](README.md) | [简体中文版](README.zh-CN.md) | [繁體中文版](README.zh-TW.md) | [한국어](README.ko-KR.md) | [Español](README.es-ES.md) | [Português](README.pt-BR.md) | [Bahasa Indonesia](README.id-ID.md)

ARS は、学術論文のリサーチ、執筆、査読、改訂を支援する 5 つの Claude Code スキルをまとめたセットです。

> **AI は副操縦士であり、機長ではありません。** 文献の探索、引用形式の整形、数値と主張の整合確認といった下作業は AI が担います。問いを立て、手法を選び、「本稿では〜と主張する」の「〜」に入る内容を決めるのはあなたです。

- **判断するのはあなたです。** パイプラインは各段階で必ず停止し、あなたの確認を待つように設計されています。研究課題と手法を選び、結果を解釈し、投稿するすべての主張に責任を持つのはあなた自身です。
- **自らの作業を点検します。** フル実行では、査読前と最終版の前に計 2 回の整合性チェックを行い、ルール上どちらも省略できません。チェックを通過しなかった場合は、どう対処するかをあなたが判断し、その判断が記録されます。
- **反論してきます。** Devil's Advocate（反論役）があなたの議論を厳しく突き、根拠なしに折れないよう指示されています。改訂後の再査読では、査読者の指摘を一つずつ確認し、あなたが説明した修正が原稿に反映されているかを照合します。
- **確認できないことを明示します。** 結果を信頼する前に、[ARSでは分からないこと](#arsでは分からないこと)をお読みください。

ARS は、AI の使用を隠すためのツールではありません。あなたが提供したサンプルから文体を学習し、機械的に聞こえる文章を指摘し、投稿先の規定に沿った AI 使用声明の下書きを作成できます。こうした設計の背景にある研究については、[設計の考え方](docs/DESIGN_RATIONALE.md)（英語）をご覧ください。

## インストール

Claude Code（CLI、VS Code、または JetBrains）を開き、次の 2 つのコマンドを入力してください。

```text
/plugin marketplace add Imbad0202/academic-research-skills
/plugin install academic-research-skills
```

その後、`/ars-plan` を実行し、執筆中の論文について説明してください。ARS が対話形式で案内を始め、章構成の設計を手伝います。

あらかじめ、比較的新しいバージョンの [Claude Code](https://docs.claude.com/en/docs/claude-code/setup) をセットアップし、サインインしておく必要があります。Markdown 出力だけならそれで十分です。そのほかは任意です。Word ファイル出力には Pandoc、PDF 出力には tectonic などの LaTeX エンジンとフォントが必要です。また、Python があると、改訂モード、クイックモード以外のスクリーニング、一部の自動チェック（査読者が推薦した文献の実在確認など）、いくつかの追加コマンド、および一部エージェントの書き込み先ファイルを制限する保護機能が利用できます。これらすべてと他のインストール方法については、[セットアップガイド](docs/SETUP.md)（英語）を参照してください。

| 利用環境 | 手順 |
|---|---|
| claude.ai または Claude Desktop（有料プラン） | このリポジトリをプラグインマーケットプレイスとして追加し、そこから `academic-research-skills` をインストールします（[手順](docs/SETUP.md#install-from-claudeai-or-claude-desktop-account-marketplace)）。通常のチャットでもスキルは動作しますが、自動保護機能（hooks）やプラグインエージェントは動きません。 |
| Codex CLI | [Codex 版](https://github.com/Imbad0202/academic-research-skills-codex)をインストールしてください。 |
| Pi | コミュニティ管理の [Pi ラッパー](pi/README.md)をインストールしてください。まず制限事項を確認してください。 |
| DeepSeek Harness およびその他のプラットフォーム | [THIRD_PARTY.md](THIRD_PARTY.md) を参照してください。メンテナーはこれらの移植版を推奨しておらず、コードの監査も行っていません。DeepSeek 版には自動保護機能が含まれていません。 |
| 単体版 Claude Science アプリ | Enterprise（2027 年 1 月 8 日）を除き、すでに終了しています。アプリにインポート済みのスキルを移行する方法は [Method 5](docs/SETUP.md#method-5-claude-science-import-v3140) に記載しています。ARS は移行手順も、Claude 内の Claude Science でスキルが動作するかも検証していません。 |

## 含まれるスキル

1 つのスキルだけを単独で使うことも、パイプライン全体を実行することもできます。やりたいことを普段の言葉で伝えると、ARS がスキルとモードを選ぶか、依頼内容が曖昧な場合は確認してきます。意図しないスキルが起動した場合は、`/ars-reviewer` や `/ars-revision` のようにコマンドで直接指定してください。

| スキル | できること | 入力例 |
|---|---|---|
| **Deep Research** v2.12.1 | 文献を探索・検証し、研究課題の整理を支援します。文献レビュー、システマティックレビュー、ファクトチェックなど 8 モード。 | 「X に関する研究の進め方を案内してください」 |
| **Academic Paper** v3.3.1 | 論文の計画、草稿執筆、改訂、引用チェック、形式変換を行います。11 モード。 | 「論文執筆を案内してください」または「この査読コメントをもとに原稿を改訂してください」 |
| **Academic Paper Reviewer** v1.11.1 | ピアレビューを模擬実行します（Journal-Fit Reviewer + 3 動的レビュアー + Devil's Advocate）。6 モード。 | 「この論文を査読してください」 |
| **SR-Screener** v1.0.0 | 検索結果を適格基準に照らしてスクリーニングします。フルスクリーニングでは、2 人の AI レビュアーが各文献を個別に判定します。一方が採用、もう一方が除外と判断した場合は、既定では 3 人目が最終判定します。クイックモードでは 1 人のレビュアーで判定します。8 モード。 | 「この研究計画書からスクリーニング手順書を作ってください」 |
| **Academic Pipeline** v3.24.7 | 下記の全工程を実行し、各段階であなたの確認を求めます。 | 「研究論文を一本まとめて執筆したいです」 |

```text
リサーチ → 執筆 → 整合性チェック → 査読 → 改訂 → 再査読 → 再改訂 → 最終整合性チェック → 最終仕上げ → プロセス要約
```

改訂の各段階は査読結果に応じて実行され、プロセス要約は任意です。

Academic Paper の草稿作成は繁体字中国語、英語、またはその両方に対応しており、片方のみを指定しない限り、要旨は両言語で作成されます。Deep Research のソクラテス式モードと Academic Paper の計画モードは、他の言語にも対応しています。お使いの言語で依頼してもスキルが起動しない場合は、コマンドを使うか、スキル名を指定してください。ARS は APA 7（既定）、Chicago、MLA、IEEE、Vancouver の各形式に対応し、Markdown、DOCX（利用可能な場合 Pandoc 経由）、LaTeX、PDF を出力できます。各モードでの指示の出し方は、[ARS の使い方](docs/USAGE.md)（英語）で確認できます。

15,000 語の論文をフル実行した場合の費用は、2026 年 12 月時点の定価ベースで、約 US$2.80〜US$7 と見積もられます（モデルによって異なり、キャッシュ割引前の金額です）。実際の費用はこれより高くなる場合があります。詳細と推奨設定は、[パフォーマンスとコスト](docs/PERFORMANCE.md)に記載しています。

ARS は実験を実行しません。論文に実験が必要な場合は、リサーチ段階のあとに一度停止し、連携ツールの [Experiment Agent](https://github.com/Imbad0202/experiment-agent) またはご自身の環境で実験を行い、その結果と記録を戻してから執筆に進んでください（[手順](docs/USAGE.md#companion-experiment-agent)）。ARS が照合するのはあなたが報告した結果と主張の整合性であり、実験そのものではありません。

## ARSでは分からないこと

ARS が点検するのは、原稿とあなたが報告したプロセスです。具体的には、引用文献が実在するか、出典が主張を裏付けているか、報告された手法・結果・図表の間に矛盾がないかを確認します。一部のチェックはサンプリングや AI の判断に依存しています。主張を引用元と照らし合わせて判定する、より踏み込んだ監査（既定では引用が 100 件を超えるとサンプリング対象になります）は既定でオフになっており、その判定用 AI は較正されていません。この機能を有効にすると、裏付けがないと判定された主張がある場合に最終ファイルの出力が止まります。有効にするには、[セットアップガイド](docs/SETUP.md#optional-environment-flags-v351)の記載に従って `ARS_CLAIM_AUDIT=1` を設定してください。

- **研究が実際に行われたことは証明できません。** ARS は、手順が実際に実施されたこと、生データが本物であること、結果が再現可能であることを証明**しません**。矛盾なく書かれた捏造であれば通過する可能性があります。詳しい境界については、[適用範囲と位置づけ](POSITIONING.md#integrity-checks-and-the-empirical-work-boundary)を参照してください。
- **査読結果は誤ることがあります。** AI レビュアーは原稿を読み違えることがあり、著者に流されたり、著者と同じ見落としを共有したりする場合もあります。フル査読では、レビュアーのうち 2 名が提案した文献が実在するかを ARS が調べ、報告された弱点と原稿を AI が照合します。ただし、提案された文献が適切かどうかまでは確認せず、これら 2 つのチェックの精度は未測定です。コメントに対応する前に必ずご自身で確認してください。現在の実運用における査読は `NOT_CALIBRATED` のままです。学術誌の採否を予測するものとして受け取らないでください。
- **ルールは指示であって、保証ではありません。** その多くは AI に従わせるためのプロンプトであり、多くはその効果が測定されていません。
- **スクリーニング判定はあくまで補助です。** 件数を報告する前に、必ずレビューチームで確認してください。

ARS は Claude 上で動作し、公開されている学術データベースで引用文献を検索します。他社モデルによるチェックは任意であり、設定と同意を行った場合にのみ実行されます。ARS 独自のスクリプトが何を送信・保存するか、またそれを無効にする方法は、[データフロー](docs/DATA_FLOWS.md)（英語）をご覧ください。既知のリスクは[リスク一覧](docs/RISK_REGISTER.md)に、お使いの環境でどの保護機能が動作するかは[制御機能の利用可否](docs/CONTROL_AVAILABILITY.md)（英語）にまとめています。

## 出力例

[実際の実行結果ファイル一式](examples/showcase/)をご覧いただけます。[最終論文](examples/showcase/full_paper_apa7.pdf)、査読レポート、整合性レポートが含まれています。

この実行結果は 2026 年 3 月の初期バージョンによるものであり、現在の性能を示すものではありません。限界も表れています。3 回の整合性チェックを経たあとも、[別の監査](examples/showcase/post_publication_audit_2026-03-09.pdf)では最終参考文献 68 件のうち 21 件に問題が見つかりました。現在のチェック機能について、この論文を用いた測定は行われていません。

この論文の著者に Claude (Anthropic) が記載されているのは、この実験で研究者がそのように指定したためです。Anthropic 社の出版物ではなく、ARS が著者性を主張するものでもありません。

## その他のドキュメント

- **仕組み:** [アーキテクチャ](docs/ARCHITECTURE.md)、[全モード一覧](MODE_REGISTRY.md)、[適用範囲と位置づけ](POSITIONING.md)
- **解説記事:** [Academic Writing Shouldn't Be a Solo Act](https://open.substack.com/pub/edwardwu223235/p/academic-writing-shouldnt-be-a-solo?r=4dczl&utm_medium=ios)（英語、全体の解説）、[中国語版](https://open.substack.com/pub/edwardwu223235/p/ai?r=4dczl&utm_medium=ios)
- **プロジェクト:** [ガバナンス](GOVERNANCE.md)、[セキュリティ](SECURITY.md)、[コントリビューション](CONTRIBUTING.md)

## Changelog

直近 3 件のリリースです。完全な履歴は [CHANGELOG.md](CHANGELOG.md) にあります。より古いバージョン（v3.21.2 以前）の日本語要約は、[アーカイブ](docs/changelog-archive/ja-JP.md)に保存されています。

### v3.24.7 (2026-12-22)

**Python を必要とする機能をお使いの場合は、ご自身で PyYAML を更新してください。** 6.0.5 より前のバージョンにはセキュリティ上の欠陥（CVE-2026-142207）があります。ARS を更新しても PyYAML は更新されず、古いバージョンについてスクリプトから警告も出ません。ターミナルで `python3 -m pip install --upgrade "PyYAML>=6.0.5"` を実行してください（Python 3.10 以降が必要です）。このリリースでは、複数の引用スタイルにおける引用チェックも修正し、Zotero、Obsidian、Covidence からのインポート不具合も修復しました。再インポート時に一部の引用キーが変わることがあるため、それらを引用している草稿を確認してください。

### v3.24.6 (2026-12-13)

指定した DOI リストに対する撤回論文チェック（任意）を追加しました。このチェックでは、対象の DOI を OpenAlex と Crossref に送信します。査読中は、まず一覧を確認したうえで実行するかどうかを選べます。リリース時点では架空データでのみテストされており、実際の照会では未検証です。また、Google が Gemini 4 Argon を廃止したため、クロスモデルチェックにおける推奨 Google モデルを Gemini 4 Neon に変更しました。この選定は暫定的なものであり、測定された精度ではなくコストと速度に基づいています。設定に Argon が残っている場合、ARS は単一モデルのみでチェックを実行します。

### v3.24.5 (2026-11-26)

Academic Paper の `full` モードでは、自身の改訂ラウンドで引用が変更された場合、引用を再チェックするようになりました。チャット上で直接依頼した変更は対象外です。Deep Research の初回文献照合では、細かな表記の違いを除きタイトルが一致すること、かつ筆頭著者の姓が一致することをルール上求めるようになりました。また、指定した主張の背後にある前提を最大 4 つまで確認するよう ARS に依頼できます。この前提チェックは主張そのものの妥当性を判定するものではなく（主張自体は別途クロスチェックされます）、複雑な主張では前提を見落とすことがあります。裏付けのある前提が 1 つもない場合でも、要約には必要な前提がすべて成り立つと表示されることがあるため、必ず個別の結果を確認してください。

## コントリビューター

**Cheng-I Wu**（吳政宜）が作成・保守しています。スキルの追加、翻訳、修正、アイデアの提供に貢献してくださった方々は [CONTRIBUTORS.md](CONTRIBUTORS.md) に記載しています。

## ライセンス

[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)。クレジットを明記すれば、非商用目的に限り ARS の共有・改変が可能です。

```text
Based on Academic Research Skills by Cheng-I Wu
https://github.com/Imbad0202/academic-research-skills
```
