import os
import io
import time
import math
import uuid
from pathlib import Path
from typing import List

try:
    # 同目录下的 OSS 上传工具
    from db_oss import AliyunOSS
except Exception:
    AliyunOSS = None  # 运行时再校验，避免导入错误影响渲染函数


def _get_css_doc_height(driver, scroll_el=None) -> int:
    try:
        if scroll_el is not None:
            h = driver.execute_script("return arguments[0].scrollHeight || 0;", scroll_el)
        else:
            h = driver.execute_script(
                "return Math.max(document.body.scrollHeight, document.documentElement.scrollHeight);"
            )
        return int(h or 0)
    except Exception:
        return 0


def _get_viewport_css_height(driver, scroll_el=None) -> int:
    try:
        if scroll_el is not None:
            h = driver.execute_script("return arguments[0].clientHeight || 0;", scroll_el)
        else:
            h = driver.execute_script(
                "return window.innerHeight || document.documentElement.clientHeight || document.body.clientHeight || 0;"
            )
        return int(h or 0)
    except Exception:
        return 0


def _stabilize_document_height(driver, timeout: float = 5.0, idle_rounds: int = 3, scroll_el=None) -> int:
    end = time.time() + max(0.5, timeout)
    last = 0
    stable = 0
    while time.time() < end:
        if scroll_el is not None:
            driver.execute_script("arguments[0].scrollTo(0, arguments[0].scrollHeight)", scroll_el)
        else:
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight)")
        time.sleep(0.25)
        h = _get_css_doc_height(driver, scroll_el)
        if h <= last:
            stable += 1
            if stable >= idle_rounds:
                break
        else:
            last = h
            stable = 0
    if scroll_el is not None:
        driver.execute_script("arguments[0].scrollTo(0, 0)", scroll_el)
    else:
        driver.execute_script("window.scrollTo(0, 0)")
    time.sleep(0.1)
    return last or _get_css_doc_height(driver, scroll_el)


def _find_scroll_target(driver):
    """返回主要滚动容器的 WebElement；若使用窗口滚动，则返回 None。"""
    try:
        return driver.execute_script(
            r"""
            (function(){
              var best = null, bestScore = 0;
              var all = Array.prototype.slice.call(document.querySelectorAll('html, body, body *'));
              for (var i=0;i<all.length;i++){
                var el = all[i];
                var sh = el.scrollHeight || 0;
                var ch = el.clientHeight || 0;
                if (sh <= 0 || ch <= 0) continue;
                if (sh <= ch + 2) continue; // 需要明显可滚动
                var style = window.getComputedStyle(el);
                var oy = style.overflowY;
                // 允许根节点与明显可滚动容器
                var ok = /(auto|scroll)/.test(oy) || el === document.body || el === document.documentElement;
                if (!ok) continue;
                // 评分以 scrollHeight 为主
                var score = sh;
                if (score > bestScore){ bestScore = score; best = el; }
              }
              // 若 body/html 更大，则返回 null 代表窗口滚动
              if (best === document.body || best === document.documentElement) return null;
              return best;
            })();
            """
        )
    except Exception:
        return None


def _apply_capture_fixes(driver, disable_fixed: bool = True) -> None:
    """在页面注入临时样式，避免滚动/粘滞布局影响截图完整性。"""
    try:
        driver.execute_script(
            r"""
            (function(disableFixed){
              try{
                var head = document.head || document.getElementsByTagName('head')[0] || document.documentElement;
                var style = document.createElement('style');
                style.id = '__CAPTURE_FIX_STYLE__';
                style.type = 'text/css';
                style.appendChild(document.createTextNode([
                  '*{scroll-behavior:auto !important;}',
                  'html, body{overflow:visible !important; height:auto !important;}',
                ].join('\n')));
                head && head.appendChild(style);
              }catch(e){}
              if(!disableFixed) return;
              try{
                var all = Array.prototype.slice.call(document.querySelectorAll('body *'));
                for (var i=0;i<all.length;i++){
                  var el = all[i];
                  var pos = window.getComputedStyle(el).position;
                  if (pos === 'fixed' || pos === 'sticky'){
                    el.setAttribute('data-capture-pos', el.style.position || '');
                    el.setAttribute('data-capture-top', el.style.top || '');
                    el.setAttribute('data-capture-bottom', el.style.bottom || '');
                    el.style.position = 'static';
                    el.style.top = 'auto';
                    el.style.bottom = 'auto';
                  }
                }
              }catch(e){}
            })(true);
            """
        )
    except Exception:
        pass


def render_html_to_image(
    html_path: str,
    image_path: str,
    css_width: int = 550,
    dpr: float = 2.0,
    wait_sec: float = 3,
    max_bitmap: int = 16384,
    one_shot: bool = True,
    disable_fixed: bool = True,
):
    """
    将本地 HTML 渲染为图片。

    - one_shot=True 时尝试使用 CDP 捕获整页，失败回退到分段拼接。
    - 返回保存的图片路径列表（通常为单张）。
    """
    try:
        from selenium import webdriver
        from selenium.webdriver.chrome.options import Options
    except Exception as e:
        raise RuntimeError("请先安装 selenium: pip install selenium") from e

    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    mobile_emulation = {
        "deviceMetrics": {
            "width": int(css_width),
            "height": 1280,
            "pixelRatio": float(dpr),
        }
    }
    options.add_experimental_option("mobileEmulation", mobile_emulation)

    driver = webdriver.Chrome(options=options)
    saved = []
    try:
        url = Path(html_path).resolve().as_uri()
        driver.get(url)
        time.sleep(wait_sec)

        if disable_fixed:
            _apply_capture_fixes(driver, disable_fixed=True)

        scroll_el = _find_scroll_target(driver)
        css_doc_height = _stabilize_document_height(driver, timeout=6.0, idle_rounds=3, scroll_el=scroll_el)
        css_doc_width = driver.execute_script(
            "return Math.max(document.body.scrollWidth, document.documentElement.scrollWidth, document.documentElement.clientWidth);"
        ) or css_width

        css_doc_width = int(css_doc_width)
        css_doc_height = int(css_doc_height)

        try:
            actual_dpr = float(driver.execute_script("return window.devicePixelRatio || 1;"))
        except Exception:
            actual_dpr = float(dpr) if dpr else 1.0
        if actual_dpr <= 0:
            actual_dpr = 1.0

        # 一次性全页截图（CDP），失败则回退到分段拼接
        if one_shot:
            try:
                metrics = driver.execute_cdp_cmd('Page.getLayoutMetrics', {})
                content_size = metrics.get('contentSize', {})
                content_h = int(math.ceil(content_size.get('height') or css_doc_height))
                driver.execute_cdp_cmd('Emulation.setDeviceMetricsOverride', {
                    'mobile': True,
                    'width': int(css_width),
                    'height': int(content_h),
                    'deviceScaleFactor': float(dpr),
                    'screenWidth': int(css_width),
                    'screenHeight': int(content_h),
                })
                time.sleep(0.1)
                shot = driver.execute_cdp_cmd('Page.captureScreenshot', {
                    'format': 'png',
                    'fromSurface': True,
                    'captureBeyondViewport': True,
                })
                import base64
                data = base64.b64decode(shot['data'])
                with open(image_path, 'wb') as f:
                    f.write(data)
                saved.append(image_path)
                return saved
            except Exception:
                pass

        # 回退：分段滚动拼接
        try:
            from PIL import Image
        except Exception as e:
            # 若未安装 Pillow，则退化为多段落盘
            base, ext = os.path.splitext(image_path)
            safe_css_h = max(600, int((max_bitmap - 200) // max(actual_dpr, 1.0)))
            viewport_css = _get_viewport_css_height(driver, scroll_el) or 1280
            viewport_h = min(2000, safe_css_h, int(viewport_css))
            driver.set_window_size(int(css_width), viewport_h)
            y = 0
            part_idx = 1
            while True:
                current_doc_h = _get_css_doc_height(driver, scroll_el) or css_doc_height
                if y >= current_doc_h:
                    break
                if scroll_el is not None:
                    driver.execute_script("arguments[0].scrollTo(0, arguments[1]);", scroll_el, int(y))
                else:
                    driver.execute_script("window.scrollTo(0, arguments[0]);", int(y))
                time.sleep(0.15)
                part_path = f"{base}__part{part_idx}{ext}"
                driver.save_screenshot(part_path)
                saved.append(part_path)
                step = _get_viewport_css_height(driver, scroll_el) or viewport_h
                y += int(step)
                part_idx += 1
            return saved

        # 使用 Pillow 拼接为单张长图
        from PIL import Image
        safe_css_h = max(600, int((max_bitmap - 200) // max(dpr, 1.0)))
        driver.set_window_size(int(css_width), min(2000, safe_css_h))
        time.sleep(0.2)

        png0 = driver.get_screenshot_as_png()
        img0 = Image.open(io.BytesIO(png0))
        scale = img0.width / float(css_width)

        segments = []
        y = 0
        prev_y = None
        prev_view_css = None
        while True:
            current_doc_h = _get_css_doc_height(driver, scroll_el) or css_doc_height
            if y >= current_doc_h:
                break
            if scroll_el is not None:
                driver.execute_script("arguments[0].scrollTo(0, arguments[1]);", scroll_el, int(y))
            else:
                driver.execute_script("window.scrollTo(0, arguments[0]);", int(y))
            time.sleep(0.15)

            png = driver.get_screenshot_as_png()
            im = Image.open(io.BytesIO(png)).convert("RGBA")

            view_css = _get_viewport_css_height(driver, scroll_el)
            if not view_css or view_css <= 0:
                view_css = int(img0.height / max(scale, 1.0))

            overlap_css = 0
            if prev_y is not None and prev_view_css is not None:
                overlap_css = max(0, (prev_y + prev_view_css) - y)

            crop_top_px = int(max(0, math.floor(overlap_css * scale)))
            view_px = int(max(0, math.ceil(view_css * scale)))
            max_keep_px = max(0, view_px - crop_top_px)

            remain_css = max(0, (current_doc_h - y))
            remain_px = int(max(0, math.ceil(remain_css * scale)))

            available_px = max(0, im.height - crop_top_px)
            keep_px = min(available_px, max_keep_px, remain_px)
            if keep_px <= 0:
                crop_top_px = 0
                keep_px = im.height

            if crop_top_px > 0 or keep_px < im.height:
                im = im.crop((0, crop_top_px, im.width, crop_top_px + keep_px))
            segments.append(im)

            step = view_css
            if not step or step <= 0:
                step = int(img0.height / max(scale, 1.0))
            prev_y = y
            prev_view_css = view_css
            y += int(step)

        total_px = sum(im.height for im in segments)
        max_output_height = 32000
        if total_px > max_output_height:
            base, ext = os.path.splitext(image_path)
            for i, im in enumerate(segments, start=1):
                out_path = f"{base}__part{i}{ext}"
                im.save(out_path)
                saved.append(out_path)
            return saved

        final_img = Image.new("RGBA", (img0.width, total_px), (255, 255, 255, 0))
        paste_y = 0
        for im in segments:
            final_img.paste(im, (0, paste_y))
            paste_y += im.height
        final_img.save(image_path)
        saved.append(image_path)
        return saved

        # 存储到oss，并且入库到 content_library_popularscience
        

    finally:
        driver.quit()


__all__ = [
    "render_html_to_image",
]


def render_html_to_image_and_upload(
    html_path: str,
    image_path: str,
    *,
    css_width: int = 550,
    dpr: float = 2.0,
    wait_sec: float = 3,
    max_bitmap: int = 16384,
    one_shot: bool = True,
    disable_fixed: bool = True,
    oss_dir: str = "popular_science/images",
    bucket: str = "picaso-static",
) -> List[str]:
    """
    渲染本地 HTML 为图片后，上传到阿里云 OSS，并返回上传后的 URL 列表。

    - 不修改原有 `render_html_to_image` 行为；
    - 生成的本地图片名将按原文件名直接上传至 `oss_dir` 目录下；
    - 返回顺序与本地生成的图片顺序一致。
    """
    # 先渲染成本地图片
    local_paths = render_html_to_image(
        html_path=html_path,
        image_path=image_path,
        css_width=css_width,
        dpr=dpr,
        wait_sec=wait_sec,
        max_bitmap=max_bitmap,
        one_shot=one_shot,
        disable_fixed=disable_fixed,
    )

    if not local_paths:
        return []

    # 运行时校验 OSS 依赖
    if AliyunOSS is None:
        raise ImportError("未找到 AliyunOSS，请确认 create_txt/H5ToCanvas/db_oss.py 可用并已安装 alibabacloud_oss_v2 依赖")

    oss_client = AliyunOSS()
    urls = ''
    for p in local_paths:
        filename = uuid.uuid4()
        key = f"{oss_dir.rstrip('/')}/{filename}.png"
        try:
            with open(p, "rb") as f:
                url = oss_client.upload_image(f, key=key, bucket=bucket)
            if url:
                urls.append(url)
        except Exception:
            # 单张失败不阻断整体流程
            continue
    
    print(urls)
    return urls


# 导出上传增强函数
__all__.append("render_html_to_image_and_upload")
