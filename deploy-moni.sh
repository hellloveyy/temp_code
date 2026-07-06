#!/bin/zsh

set -e
set -u
set -o pipefail

cd "${0:A:h}"

VERCEL_PKG="${VERCEL_PKG:-vercel@54.20.0}"
VERCEL_PROJECT="${VERCEL_PROJECT:-moni-gby-ai}"
CUSTOM_DOMAIN="${CUSTOM_DOMAIN:-moni.gby.ai}"
RESULT_DIR="${RESULT_DIR:-shuziren/模拟照片结果图}"
SOURCE_DIR="${SOURCE_DIR:-shuziren/模拟照片原图}"
DEPLOY_ROOT="${DEPLOY_ROOT:-.vercel-deploy/$VERCEL_PROJECT}"
MAX_DEPLOY_ATTEMPTS="${MAX_DEPLOY_ATTEMPTS:-3}"
VERCEL_NODE_OPTIONS="${NODE_OPTIONS:-}"

if node --help 2>/dev/null | grep -q -- '--use-env-proxy'; then
  case " $VERCEL_NODE_OPTIONS " in
    *" --use-env-proxy "*) ;;
    *) VERCEL_NODE_OPTIONS="${VERCEL_NODE_OPTIONS:+$VERCEL_NODE_OPTIONS }--use-env-proxy" ;;
  esac
fi

vercel_cli() {
  NODE_OPTIONS="$VERCEL_NODE_OPTIONS" npx --yes "$VERCEL_PKG" "$@"
}

require_path() {
  local path="$1"
  local label="$2"

  if [ ! -e "$path" ]; then
    echo "❌ 缺少$label：$path" >&2
    exit 1
  fi
}

copy_static_dir() {
  local from="$1"
  local to="$2"

  rm -rf "$to"
  mkdir -p "$to"

  if command -v rsync >/dev/null 2>&1; then
    rsync -a --delete --exclude .DS_Store "$from"/ "$to"/
  else
    cp -R "$from"/. "$to"/
    find "$to" -name .DS_Store -delete
  fi
}

prepare_deploy_package() {
  require_path "$RESULT_DIR/index.html" "结果页"
  require_path "$SOURCE_DIR" "原图目录"

  rm -rf "$DEPLOY_ROOT"
  mkdir -p "$DEPLOY_ROOT"

  copy_static_dir "$RESULT_DIR" "$DEPLOY_ROOT/模拟照片结果图"
  copy_static_dir "$SOURCE_DIR" "$DEPLOY_ROOT/模拟照片原图"

  cat > "$DEPLOY_ROOT/vercel.json" <<'JSON'
{
  "redirects": [
    {
      "source": "/",
      "destination": "/%E6%A8%A1%E6%8B%9F%E7%85%A7%E7%89%87%E7%BB%93%E6%9E%9C%E5%9B%BE/index.html",
      "permanent": false
    }
  ]
}
JSON
}

run_deploy_with_retry() {
  local attempt=1
  local output=""
  local deploy_exit_code=0

  while [ "$attempt" -le "$MAX_DEPLOY_ATTEMPTS" ]; do
    echo "部署尝试 $attempt/$MAX_DEPLOY_ATTEMPTS..." >&2

    set +e
    output=$(vercel_cli deploy "$DEPLOY_ROOT" --prod --yes --project "$VERCEL_PROJECT" --archive=tgz 2>&1 | tee /dev/stderr)
    deploy_exit_code=$?
    set -e

    if [ "$deploy_exit_code" -eq 0 ]; then
      printf '%s\n' "$output"
      return 0
    fi

    if echo "$output" | grep -Eqi 'FetchError|TLS|ECONNRESET|ETIMEDOUT|ENOTFOUND|socket disconnected|network'; then
      echo "⚠️  Vercel 网络连接失败，准备重试..." >&2
      sleep $((attempt * 2))
      attempt=$((attempt + 1))
      continue
    fi

    echo "❌ Vercel 部署失败：" >&2
    printf '%s\n' "$output" >&2
    return "$deploy_exit_code"
  done

  echo "❌ Vercel 部署连续 $MAX_DEPLOY_ATTEMPTS 次网络失败。" >&2
  echo "请检查当前网络、代理/VPN、DNS，或稍后重试。" >&2
  return 1
}

echo "1/5 准备静态部署目录..."
prepare_deploy_package

echo "2/5 部署到 Vercel Production..."
DEPLOY_OUTPUT=$(run_deploy_with_retry)

PROD_URL=$(echo "$DEPLOY_OUTPUT" | grep -Eo 'https://[^[:space:]]+\.vercel\.app' | tail -n 1 || true)

if [ -z "$PROD_URL" ]; then
  echo "❌ 部署命令已结束，但没有从 Vercel 输出中识别到 Production 地址。"
  echo "请检查上面的 Vercel 输出，或手动运行：NODE_OPTIONS=\"$VERCEL_NODE_OPTIONS\" npx --yes $VERCEL_PKG deploy \"$DEPLOY_ROOT\" --prod --yes --project \"$VERCEL_PROJECT\" --archive=tgz"
  exit 1
fi

echo "3/5 绑定正式域名 $CUSTOM_DOMAIN..."
vercel_cli alias set "$PROD_URL" "$CUSTOM_DOMAIN"

echo "4/5 验证正式域名..."
curl -I -L --max-time 30 "https://$CUSTOM_DOMAIN"

echo "5/5 清理临时部署目录..."
rm -rf "$DEPLOY_ROOT"

echo "✅ 部署完成：$PROD_URL 已绑定到 https://$CUSTOM_DOMAIN"
