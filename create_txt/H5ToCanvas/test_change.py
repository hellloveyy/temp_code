from bs4 import BeautifulSoup

p = '/Users/lizhihua/Downloads/temp_code/create_txt/H5ToCanvas/嗨体2.5+半岛超声炮黄金版+.html'

with open(p, 'r', encoding='utf-8') as f:
    soup = BeautifulSoup(f, 'html.parser')

# 示例：修改 H1 文本（可按需保留/删除）
h1 = soup.find('h1')
if h1:
    h1.clear()
    h1.append('新标题')

# 追加片段：不要直接 append 字符串，否则会被转义
fragment = '''
<section class="content-block" style="max-width:550px;margin: 0 1rem 2rem 1rem;background-color: rgba(255, 255, 255, 0.8);border-radius: 1rem;padding: 1.5rem;box-shadow: 0 4px 15px rgba(0, 0, 0, 0.05);">
    <div class="flex items-center gap-4">
        <div class="basis-[60%] flex-1 min-w-0 space-y-3">
            <div class="text-center rounded-lg px-4 bg-gradient-to-r from-amber-300/70 to-amber-100/40 text-[#7a4a2f] shadow-sm ring-1 ring-amber-300/60" style="padding-top: 1rem; padding-bottom: 1rem;">
                活动结束后恢复原价
            </div>
            <div class="text-center rounded-lg px-4 bg-gradient-to-r from-amber-300/70 to-amber-100/40 text-[#7a4a2f] shadow-sm ring-1 ring-amber-300/60" style="padding-top: 1rem; padding-bottom: 1rem;">
                所有产品均支持扫码验真
            </div>
            <div class="text-center rounded-lg px-4 bg-gradient-to-r from-amber-300/70 to-amber-100/40 text-[#7a4a2f] shadow-sm ring-1 ring-amber-300/60" style="padding-top: 1rem; padding-bottom: 1rem;">
                更有 1V1 专人讲解哦
            </div>
        </div>
        <div class="basis-[45%] shrink-0 w-32 text-center">
            <div class="mb-3 text-base font-medium-2 text-[#7a4a2f]">梅朵（北京）医疗美容诊所</div>
            <img src="../chudian_二维码.jpg.png" alt="扫码咨询" class="mx-auto rounded-lg shadow-md" style="width: 80%;"/>
        </div>
    </div>
</section>
'''

# 将片段解析为 Tag 再附加
frag_soup = BeautifulSoup(fragment, 'html.parser')
section_tag = frag_soup.section  # 取出 section 这个标签

target = soup.find('body')  # 也可换成 soup.select_one('main')
if target and section_tag:
    target.append(section_tag)

with open(p, 'w', encoding='utf-8') as f:
    f.write(str(soup))
