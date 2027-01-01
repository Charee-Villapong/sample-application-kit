# 試供品・無料サンプル申し込みキット

AIエージェント（Museなど）が、無料の試供品・サンプルを安全に申し込むための決まりと道具一式。
電話勧誘や個人情報の第三者提供に引っかからないための確認手順を、実運用の経験からまとめたもの。

## おかんのMuseへの渡し方

本人（70代想定）がやることは、Museに「試供品申し込んで」と言うだけ。
候補探し・規約確認・申込・記録は全部Muse側で進め、本人には平たい言葉で1つずつ聞く形にしてある。

1. このリポジトリのURLを、そのままMuseに渡す。
2. Museに「このリポジトリの `skill/sample-application/` をカスタムスキルとして入れて」と頼む。
   - Museの場合は `~/workspace/custom-skills/sample-application/` にフォルダごとコピーする。
3. `templates/profile.example.json` をコピーして、本人の情報を入れた `profile.local.json` を作る。
   - 個人情報ファイルはGitに入れない（`.gitignore` 済み）。
4. あとは「試供品申し込んで」と頼めば、スキルが候補探し→規約確認→申込→記録まで進める。

## 中身

- `skill/sample-application/SKILL.md` — エージェント向けの手順書（本丸）
- `tools/entry_check.py` — 規約チェックの判定・件数集計・当選見込みをコードで決める道具
- `tools/test_entry_check.py` — そのテスト
- `templates/profile.example.json` — 申込者情報のひな形（空欄）
- `templates/record.example.json` — 申込記録のひな形

## 大原則（3つだけ）

1. **送料含めて完全無料だけ。** 商品0円でも送料がかかるものは申し込まない。
2. **電話勧誘・訪問案内・第三者提供があるものは申し込まない。** 規約ページを実際に開いて読む。読めなければ申し込まない。
3. **モニター義務（感想投稿・写真提出など）が付くものは申し込まない。** 名前が「モニター」でも義務がなければ可。

詳しい手順と除外リストは `skill/sample-application/SKILL.md` を読むこと。
