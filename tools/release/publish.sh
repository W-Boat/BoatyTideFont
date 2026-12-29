#!/usr/bin/env bash
# Only the upstream candidate and release jobs run this script. No dependency installation here.
set -euo pipefail
repo=W-Boat/BoatyTideFont
[[ $GITHUB_REPOSITORY == "$repo" ]]
[[ $TAG =~ ^v[1-9][0-9]*\.[0-9]{3}$ && $TAG == "v$(cat VERSION)" ]]
target=refs/heads/main
if [[ $# == 1 && $1 == --candidate ]]; then
  [[ $GITHUB_EVENT_NAME == workflow_dispatch ]]
  target="refs/heads/release/${TAG#v}"
else
  [[ $# == 0 ]]
fi
[[ $GITHUB_REF == "$target" ]]
[[ $(git rev-parse HEAD) == "$GITHUB_SHA" ]]
[[ $(git ls-remote origin "$target" | cut -f1) == "$GITHUB_SHA" ]] || {
  echo 'The branch has moved. Build the reviewed version from the new tip.' >&2
  exit 1
}
existing=$(git ls-remote --tags origin "refs/tags/$TAG")
if [[ -n $existing ]]; then
  echo "Refusing to replace the existing tag $TAG" >&2
  exit 1
fi
if [[ $target == refs/heads/main ]]; then
  notes="releases/$TAG.md"
  [[ -s $notes ]] || { echo "Missing release notes: $notes" >&2; exit 1; }
  drafts=$(gh api --paginate "repos/$repo/releases?per_page=100" --jq '.[].tag_name')
  if grep -Fqx "$TAG" <<< "$drafts"; then
    echo 'A release or draft already exists. Inspect it before retrying.' >&2
    exit 1
  fi
fi

# Only tracked public data and the explicitly listed new release files are allowed.
incoming=$RUNNER_TEMP/boaty-dist
if [[ -n $(find "$incoming" -type l -print -quit) ]]; then exit 1; fi
while IFS= read -r -d '' path; do
  rel=${path#"$incoming"/}
  case "$rel" in
    README.md|index.html|fonts/README.md|fonts/*/*.ttf|fonts/*/*.woff2|glyphs/catalog.js|\
    downloads/BoatyTide-*.zip|downloads/SHA256SUMS.txt|assets/*.svg|assets/*.png|assets/*.woff2|\
    assets/coverage.js|assets/outlines.js|manual/index.html|manual/inside.webp|manual/BoatyTide.pdf|\
    manual/book-*.woff2|specimens/*.pdf|specimens/*.svg|specimens/*.docx|tools/site/buttons/*.svg|tools/site/badges/*.svg) ;;
    *) echo "Unexpected build output $rel" >&2; exit 1 ;;
  esac
  if [[ $rel != downloads/SHA256SUMS.txt && ! ( $TAG == v3.002 && $rel == downloads/BoatyTide-Update.zip ) ]]; then
    git ls-files --error-unmatch -- "$rel" >/dev/null
  fi
  cp -- "$path" "$rel"
  git add -- "$rel"
done < <(find "$incoming" -type f -print0)

assets=(downloads/BoatyTide-{TTF,Web,Grade,Offline}.zip)
if [[ $TAG == v3.002 ]]; then
  sha256sum --strict -c "releases/$TAG.sha256"
  assets+=(downloads/BoatyTide-Update.zip)
fi
assets+=(specimens/Atlas.pdf specimens/Ferry.docx downloads/SHA256SUMS.txt)
for path in "${assets[@]}"; do [[ -s "$incoming/$path" ]]; done
[[ $(wc -l < downloads/SHA256SUMS.txt) -eq $((${#assets[@]} - 1)) ]]
verify=$RUNNER_TEMP/boaty-verify
mkdir -p "$verify"
cp -- "${assets[@]}" "$verify/"
(cd "$verify" && sha256sum -c SHA256SUMS.txt)
git config user.name 'github-actions[bot]'
git config user.email '41898282+github-actions[bot]@users.noreply.github.com'
if ! git diff --cached --quiet; then
  git commit -m "更新舟汐体 ${TAG#v} 的字体、字样与下载包"
  git push origin "HEAD:$target"
fi
commit=$(git rev-parse HEAD)
[[ $(git ls-remote origin "$target" | cut -f1) == "$commit" ]]
if [[ $target != refs/heads/main ]]; then
  echo "Prepared $TAG on $target at $commit" >> "$GITHUB_STEP_SUMMARY"
  exit 0
fi
gh release create "$TAG" "${assets[@]}" --repo "$repo" --draft --target "$commit" \
  --title "舟汐体 ${TAG#v} · Boaty Tide" --notes-file "$notes"
gh release view "$TAG" --repo "$repo" --json body,isDraft,targetCommitish > "$verify/draft.json"
python3 - "$verify/draft.json" "$notes" "$commit" <<'PY'
import json, sys
from pathlib import Path
draft, notes, commit = sys.argv[1:]
data = json.loads(Path(draft).read_bytes())
if not data['isDraft'] or data['targetCommitish'] != commit:
    sys.exit('Unexpected release target or publication state')
if data['body'].replace('\r\n', '\n').rstrip('\n') != Path(notes).read_text('utf-8').rstrip('\n'):
    sys.exit('Draft differs from the full release notes')
PY
download="$RUNNER_TEMP/boaty-download"
gh release download "$TAG" --repo "$repo" --dir "$download"
for path in "${assets[@]}"; do cmp -- "$path" "$download/${path##*/}"; done
(cd "$download" && sha256sum -c SHA256SUMS.txt)
gh release edit "$TAG" --repo "$repo" --draft=false --latest --target "$commit"
echo "Published [$TAG](https://github.com/$repo/releases/tag/$TAG) from $commit" >> "$GITHUB_STEP_SUMMARY"
