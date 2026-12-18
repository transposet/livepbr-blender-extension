# SPDX-License-Identifier: GPL-3.0-or-later
"""Native Blender i18n dictionary and isolated translation context for LivePBR."""

from __future__ import annotations

from typing import Any

try:
    import bpy
except ImportError:  # pragma: no cover - allows standalone unit tests outside Blender
    bpy = None  # type: ignore[assignment]

# Dedicated RNA/UI translation context prevents Blender's global "*" dictionary from
# mistranslating domain labels (e.g. "Red" -> "红", "Light" -> "灯光", "Tile" -> "分块", "Paint" -> "绘制").
I18N_CTX = "LIVEPBR"

COLOR_FAMILY_ITEMS: list[tuple[str, str, str]] = [
    ("all", "All Colors", "Show materials of every dominant color"),
    ("red", "Red", "Red, crimson, and burgundy surfaces"),
    ("orange", "Orange", "Orange, terracotta, and copper surfaces"),
    ("yellow", "Gold / Yellow", "Brass, gold, amber, and warm yellow surfaces"),
    ("green", "Green", "Foliage, moss, jade, and green surfaces"),
    ("teal", "Teal / Cyan", "Turquoise, teal, and patina surfaces"),
    ("blue", "Blue", "Cobalt, denim, water, and blue surfaces"),
    ("purple", "Purple", "Violet, lavender, and purple surfaces"),
    ("brown", "Brown / Wood", "Wood, leather, soil, and warm brown surfaces"),
    ("beige", "Beige / Cream", "Travertine, cream plaster, ivory, sand, and linen"),
    ("white", "White", "Carrara marble, white tile, frosted glass, and pale surfaces"),
    ("gray", "Gray / Silver", "Concrete, brushed steel, granite, slate, and galvanized metal"),
    ("black", "Black / Charcoal", "Obsidian, basalt, black leather, charcoal, and dark rubber"),
]

COLOR_FAMILY_LABELS: dict[str, str] = {ident: label for ident, label, _ in COLOR_FAMILY_ITEMS}

CATEGORY_LABELS: dict[str, str] = {
    "asphalt": "Asphalt",
    "brick": "Brick",
    "concrete": "Concrete",
    "fabric": "Fabric",
    "facade": "Facade",
    "food": "Food",
    "glass": "Glass",
    "ground": "Ground",
    "leather": "Leather",
    "metal": "Metal",
    "organic": "Organic",
    "paint": "Paint",
    "paper": "Paper",
    "plants": "Plants",
    "plaster": "Plaster",
    "plastic": "Plastic",
    "roofing": "Roofing",
    "stone": "Stone",
    "synthetic": "Synthetic",
    "tile": "Tile",
    "water": "Water",
    "wood": "Wood",
}

_ZH_HANS: dict[tuple[str, str], str] = {
    # Color filter items & descriptions
    (I18N_CTX, "All Colors"): "全部颜色",
    (I18N_CTX, "Red"): "红色",
    (I18N_CTX, "Orange"): "橙色",
    (I18N_CTX, "Gold / Yellow"): "金色 / 黄色",
    (I18N_CTX, "Green"): "绿色",
    (I18N_CTX, "Teal / Cyan"): "青绿 / 青色",
    (I18N_CTX, "Blue"): "蓝色",
    (I18N_CTX, "Purple"): "紫色",
    (I18N_CTX, "Brown / Wood"): "棕色 / 木色",
    (I18N_CTX, "Beige / Cream"): "米色 / 奶油",
    (I18N_CTX, "White"): "白色",
    (I18N_CTX, "Gray / Silver"): "灰银",
    (I18N_CTX, "Black / Charcoal"): "黑色 / 炭黑",
    ("*", "Show materials of every dominant color"): "显示所有主色系的材质",
    ("*", "Red, crimson, and burgundy surfaces"): "红色、绯红与酒红色表面",
    ("*", "Orange, terracotta, and copper surfaces"): "橙色、陶土与红铜色表面",
    ("*", "Brass, gold, amber, and warm yellow surfaces"): "黄铜、金色、琥珀与暖黄色表面",
    ("*", "Foliage, moss, jade, and green surfaces"): "植被、苔藓、玉石与绿色表面",
    ("*", "Turquoise, teal, and patina surfaces"): "绿松石、蓝绿与铜绿表面",
    ("*", "Cobalt, denim, water, and blue surfaces"): "钴蓝、丹宁、水体与蓝色表面",
    ("*", "Violet, lavender, and purple surfaces"): "紫罗兰、薰衣草与紫色表面",
    ("*", "Wood, leather, soil, and warm brown surfaces"): "木材、皮革、泥土与暖棕色表面",
    ("*", "Travertine, cream plaster, ivory, sand, and linen"): "洞石、奶油灰泥、象牙白、砂岩与原色亚麻",
    ("*", "Carrara marble, white tile, frosted glass, and pale surfaces"): "白大理石、白瓷砖、磨砂玻璃与纯白表面",
    ("*", "Concrete, brushed steel, granite, slate, and galvanized metal"): "混凝土、拉丝不锈钢、花岗岩、板岩与银灰金属",
    ("*", "Obsidian, basalt, black leather, charcoal, and dark rubber"): "黑曜石、玄武岩、黑皮革、炭黑与深色橡胶",
    # Categories
    (I18N_CTX, "All Categories"): "全部类别",
    (I18N_CTX, "Asphalt"): "沥青路面",
    (I18N_CTX, "Brick"): "砖墙",
    (I18N_CTX, "Concrete"): "混凝土",
    (I18N_CTX, "Fabric"): "织物布料",
    (I18N_CTX, "Facade"): "建筑立面",
    (I18N_CTX, "Food"): "食品",
    (I18N_CTX, "Glass"): "玻璃",
    (I18N_CTX, "Ground"): "自然地面",
    (I18N_CTX, "Leather"): "皮革",
    (I18N_CTX, "Metal"): "金属",
    (I18N_CTX, "Organic"): "有机生物",
    (I18N_CTX, "Paint"): "漆面涂料",
    (I18N_CTX, "Paper"): "纸张壁纸",
    (I18N_CTX, "Plants"): "植物植被",
    (I18N_CTX, "Plaster"): "灰泥石膏",
    (I18N_CTX, "Plastic"): "塑料",
    (I18N_CTX, "Roofing"): "屋面瓦片",
    (I18N_CTX, "Stone"): "石材",
    (I18N_CTX, "Synthetic"): "合成材料",
    (I18N_CTX, "Tile"): "瓷砖铺装",
    (I18N_CTX, "Water"): "水体",
    (I18N_CTX, "Wood"): "木材",
    # Panel & controls
    (I18N_CTX, "LivePBR CC0 Library"): "LivePBR CC0 材质库",
    (I18N_CTX, "Search"): "搜索",
    (I18N_CTX, "Category"): "类别",
    (I18N_CTX, "Color"): "颜色",
    (I18N_CTX, "OpenPBR Only"): "仅看 OpenPBR",
    (I18N_CTX, "Resolution"): "分辨率",
    (I18N_CTX, "1K ZIP"): "1K 贴图包",
    (I18N_CTX, "2K ZIP"): "2K 贴图包",
    (I18N_CTX, "Mark as Asset"): "标记为资产",
    (I18N_CTX, "Sync Catalog"): "同步目录",
    (I18N_CTX, "Syncing..."): "同步中...",
    (I18N_CTX, "Refresh ({count})"): "刷新 ({count})",
    (I18N_CTX, "Reset Filters"): "重置筛选",
    (I18N_CTX, "Blender Online Access is disabled."): "Blender 在线访问已关闭。",
    (I18N_CTX, "Enable: Preferences -> System -> Network."): "请开启：偏好设置 → 系统 → 网络。",
    (I18N_CTX, "Materials ({count} shown):"): "材质列表（显示 {count} 项）：",
    (I18N_CTX, "Import & Apply ({res})"): "导入并应用 ({res})",
    (I18N_CTX, "Importing {res}..."): "正在导入 {res}...",
    (I18N_CTX, "Add Only"): "仅添加材质",
    (I18N_CTX, "To Asset Browser"): "加入资产浏览器",
    (I18N_CTX, "4K WebGPU Studio"): "4K WebGPU 工作室",
    (I18N_CTX, "Web Page"): "网页详情",
    (I18N_CTX, "Open Local Cache Folder"): "打开本地缓存目录",
    # Preferences
    (I18N_CTX, "Cache Folder"): "缓存目录",
    (I18N_CTX, "Default Resolution"): "默认分辨率",
    (I18N_CTX, "2K (2048px)"): "2K (2048px)",
    (I18N_CTX, "1K (1024px)"): "1K (1024px)",
    (I18N_CTX, "Multiply AO into Base Color"): "将 AO 正片叠底混入基础色",
    (I18N_CTX, "Auto-Calibrate Displacement Height"): "按材质自动校准物理置换高度",
    (I18N_CTX, "Displacement Scale"): "置换缩放",
    (I18N_CTX, "Apply Real-World Physical UV Scale"): "应用真实物理尺寸 UV 缩放",
    (I18N_CTX, "Auto-Mark Imported Materials as Assets"): "导入材质时自动标记为资产",
    # Status messages & update notice
    (I18N_CTX, "Click Sync Catalog to load 850+ CC0 PBR materials."): "点击“同步目录”加载 850+ CC0 PBR 材质。",
    (I18N_CTX, "Update v{latest} available (current v{current})"): "发现新版本 v{latest}（当前 v{current}）",
    (I18N_CTX, "Get Update on LivePBR.com"): "前往 LivePBR.com 获取更新",
    (I18N_CTX, "Installed Version: v{version}"): "当前已安装版本：v{version}",
    (I18N_CTX, "Dismiss Update Notice"): "忽略此版本提示",
    (I18N_CTX, "Syncing LivePBR CC0 catalog..."): "正在同步 LivePBR CC0 材质目录...",
    (I18N_CTX, "Loaded {count} CC0 PBR materials."): "已加载 {count} 个 CC0 PBR 材质。",
    (I18N_CTX, "Downloading {title} ({res})..."): "正在下载 {title} ({res})...",
    (I18N_CTX, " · Marked as Asset"): " · 已标记为资产",
    (I18N_CTX, "Applied '{name}' to {count} object(s) ({maps} maps){asset}."): "已将 '{name}' 应用到 {count} 个物体（{maps} 张贴图）{asset}。",
    (I18N_CTX, "Created material '{name}' ({maps} maps){asset}."): "已创建材质 '{name}'（{maps} 张贴图）{asset}。",
}

_ZH_HANT: dict[tuple[str, str], str] = {
    # Color filter items & descriptions
    (I18N_CTX, "All Colors"): "全部顏色",
    (I18N_CTX, "Red"): "紅色",
    (I18N_CTX, "Orange"): "橙色",
    (I18N_CTX, "Gold / Yellow"): "金色 / 黃色",
    (I18N_CTX, "Green"): "綠色",
    (I18N_CTX, "Teal / Cyan"): "青綠 / 青色",
    (I18N_CTX, "Blue"): "藍色",
    (I18N_CTX, "Purple"): "紫色",
    (I18N_CTX, "Brown / Wood"): "棕色 / 木色",
    (I18N_CTX, "Beige / Cream"): "米色 / 奶油",
    (I18N_CTX, "White"): "白色",
    (I18N_CTX, "Gray / Silver"): "灰銀",
    (I18N_CTX, "Black / Charcoal"): "黑色 / 炭黑",
    ("*", "Show materials of every dominant color"): "顯示所有主色系的材質",
    ("*", "Red, crimson, and burgundy surfaces"): "紅色、緋紅與酒紅色表面",
    ("*", "Orange, terracotta, and copper surfaces"): "橙色、陶土與紅銅色表面",
    ("*", "Brass, gold, amber, and warm yellow surfaces"): "黃銅、金色、琥珀與暖黃色表面",
    ("*", "Foliage, moss, jade, and green surfaces"): "植被、苔蘚、玉石與綠色表面",
    ("*", "Turquoise, teal, and patina surfaces"): "綠松石、藍綠與銅綠表面",
    ("*", "Cobalt, denim, water, and blue surfaces"): "鈷藍、丹寧、水體與藍色表面",
    ("*", "Violet, lavender, and purple surfaces"): "紫羅蘭、薰衣草與紫色表面",
    ("*", "Wood, leather, soil, and warm brown surfaces"): "木材、皮革、泥土與暖棕色表面",
    ("*", "Travertine, cream plaster, ivory, sand, and linen"): "洞石、奶油灰泥、象牙白、砂岩與原色亞麻",
    ("*", "Carrara marble, white tile, frosted glass, and pale surfaces"): "白大理石、白瓷磚、磨砂玻璃與純白表面",
    ("*", "Concrete, brushed steel, granite, slate, and galvanized metal"): "混凝土、拉絲不鏽鋼、花崗岩、板岩與銀灰金屬",
    ("*", "Obsidian, basalt, black leather, charcoal, and dark rubber"): "黑曜石、玄武岩、黑皮革、炭黑與深色橡膠",
    # Categories
    (I18N_CTX, "All Categories"): "全部類別",
    (I18N_CTX, "Asphalt"): "瀝青路面",
    (I18N_CTX, "Brick"): "磚牆",
    (I18N_CTX, "Concrete"): "混凝土",
    (I18N_CTX, "Fabric"): "織物布料",
    (I18N_CTX, "Facade"): "建築立面",
    (I18N_CTX, "Food"): "食品",
    (I18N_CTX, "Glass"): "玻璃",
    (I18N_CTX, "Ground"): "自然地面",
    (I18N_CTX, "Leather"): "皮革",
    (I18N_CTX, "Metal"): "金屬",
    (I18N_CTX, "Organic"): "有機生物",
    (I18N_CTX, "Paint"): "漆面塗料",
    (I18N_CTX, "Paper"): "紙張壁紙",
    (I18N_CTX, "Plants"): "植物植被",
    (I18N_CTX, "Plaster"): "灰泥石膏",
    (I18N_CTX, "Plastic"): "塑膠",
    (I18N_CTX, "Roofing"): "屋面瓦片",
    (I18N_CTX, "Stone"): "石材",
    (I18N_CTX, "Synthetic"): "合成材料",
    (I18N_CTX, "Tile"): "瓷磚鋪裝",
    (I18N_CTX, "Water"): "水體",
    (I18N_CTX, "Wood"): "木材",
    # Panel & controls
    (I18N_CTX, "LivePBR CC0 Library"): "LivePBR CC0 材質庫",
    (I18N_CTX, "Search"): "搜尋",
    (I18N_CTX, "Category"): "類別",
    (I18N_CTX, "Color"): "顏色",
    (I18N_CTX, "OpenPBR Only"): "僅看 OpenPBR",
    (I18N_CTX, "Resolution"): "解析度",
    (I18N_CTX, "1K ZIP"): "1K 貼圖包",
    (I18N_CTX, "2K ZIP"): "2K 貼圖包",
    (I18N_CTX, "Mark as Asset"): "標記為資產",
    (I18N_CTX, "Sync Catalog"): "同步目錄",
    (I18N_CTX, "Syncing..."): "同步中...",
    (I18N_CTX, "Refresh ({count})"): "重新整理 ({count})",
    (I18N_CTX, "Reset Filters"): "重設篩選",
    (I18N_CTX, "Blender Online Access is disabled."): "Blender 線上存取已關閉。",
    (I18N_CTX, "Enable: Preferences -> System -> Network."): "請開啟：偏好設定 → 系統 → 網路。",
    (I18N_CTX, "Materials ({count} shown):"): "材質清單（顯示 {count} 項）：",
    (I18N_CTX, "Import & Apply ({res})"): "匯入並套用 ({res})",
    (I18N_CTX, "Importing {res}..."): "正在匯入 {res}...",
    (I18N_CTX, "Add Only"): "僅新增材質",
    (I18N_CTX, "To Asset Browser"): "加入資產瀏覽器",
    (I18N_CTX, "4K WebGPU Studio"): "4K WebGPU 工作室",
    (I18N_CTX, "Web Page"): "網頁詳情",
    (I18N_CTX, "Open Local Cache Folder"): "開啟本機快取資料夾",
    # Preferences
    (I18N_CTX, "Cache Folder"): "快取資料夾",
    (I18N_CTX, "Default Resolution"): "預設解析度",
    (I18N_CTX, "2K (2048px)"): "2K (2048px)",
    (I18N_CTX, "1K (1024px)"): "1K (1024px)",
    (I18N_CTX, "Multiply AO into Base Color"): "將 AO 正片疊底混入基礎色",
    (I18N_CTX, "Auto-Calibrate Displacement Height"): "依材質自動校準物理置換高度",
    (I18N_CTX, "Displacement Scale"): "置換縮放",
    (I18N_CTX, "Apply Real-World Physical UV Scale"): "套用真實物理尺寸 UV 縮放",
    (I18N_CTX, "Auto-Mark Imported Materials as Assets"): "匯入材質時自動標記為資產",
    # Status messages & update notice
    (I18N_CTX, "Click Sync Catalog to load 850+ CC0 PBR materials."): "點擊「同步目錄」載入 850+ CC0 PBR 材質。",
    (I18N_CTX, "Update v{latest} available (current v{current})"): "發現新版本 v{latest}（目前 v{current}）",
    (I18N_CTX, "Get Update on LivePBR.com"): "前往 LivePBR.com 取得更新",
    (I18N_CTX, "Installed Version: v{version}"): "目前已安裝版本：v{version}",
    (I18N_CTX, "Dismiss Update Notice"): "忽略此版本提示",
    (I18N_CTX, "Syncing LivePBR CC0 catalog..."): "正在同步 LivePBR CC0 材質目錄...",
    (I18N_CTX, "Loaded {count} CC0 PBR materials."): "已載入 {count} 個 CC0 PBR 材質。",
    (I18N_CTX, "Downloading {title} ({res})..."): "正在下載 {title} ({res})...",
    (I18N_CTX, " · Marked as Asset"): " · 已標記為資產",
    (I18N_CTX, "Applied '{name}' to {count} object(s) ({maps} maps){asset}."): "已將 '{name}' 套用到 {count} 個物件（{maps} 張貼圖）{asset}。",
    (I18N_CTX, "Created material '{name}' ({maps} maps){asset}."): "已建立材質 '{name}'（{maps} 張貼圖）{asset}。",
}

_JA_JP: dict[tuple[str, str], str] = {
    # Color filter items & descriptions
    (I18N_CTX, "All Colors"): "すべての色",
    (I18N_CTX, "Red"): "赤",
    (I18N_CTX, "Orange"): "オレンジ",
    (I18N_CTX, "Gold / Yellow"): "ゴールド / 黄",
    (I18N_CTX, "Green"): "緑",
    (I18N_CTX, "Teal / Cyan"): "ティール / シアン",
    (I18N_CTX, "Blue"): "青",
    (I18N_CTX, "Purple"): "紫",
    (I18N_CTX, "Brown / Wood"): "ブラウン / 木目",
    (I18N_CTX, "Beige / Cream"): "ベージュ / クリーム",
    (I18N_CTX, "White"): "白",
    (I18N_CTX, "Gray / Silver"): "グレー / シルバー",
    (I18N_CTX, "Black / Charcoal"): "黒 / チャコール",
    # Categories
    (I18N_CTX, "All Categories"): "すべてのカテゴリ",
    (I18N_CTX, "Asphalt"): "アスファルト",
    (I18N_CTX, "Brick"): "レンガ",
    (I18N_CTX, "Concrete"): "コンクリート",
    (I18N_CTX, "Fabric"): "布・ファブリック",
    (I18N_CTX, "Facade"): "外壁・ファサード",
    (I18N_CTX, "Food"): "食品",
    (I18N_CTX, "Glass"): "ガラス",
    (I18N_CTX, "Ground"): "地面・地形",
    (I18N_CTX, "Leather"): "革・レザー",
    (I18N_CTX, "Metal"): "金属",
    (I18N_CTX, "Organic"): "有機・肌",
    (I18N_CTX, "Paint"): "塗装・ペイント",
    (I18N_CTX, "Paper"): "紙・壁紙",
    (I18N_CTX, "Plants"): "植物",
    (I18N_CTX, "Plaster"): "漆喰・石膏",
    (I18N_CTX, "Plastic"): "プラスチック",
    (I18N_CTX, "Roofing"): "屋根・瓦",
    (I18N_CTX, "Stone"): "石材",
    (I18N_CTX, "Synthetic"): "合成素材",
    (I18N_CTX, "Tile"): "タイル",
    (I18N_CTX, "Water"): "水",
    (I18N_CTX, "Wood"): "木材",
    # Panel & controls
    (I18N_CTX, "LivePBR CC0 Library"): "LivePBR CC0 ライブラリ",
    (I18N_CTX, "Search"): "検索",
    (I18N_CTX, "Category"): "カテゴリ",
    (I18N_CTX, "Color"): "色",
    (I18N_CTX, "OpenPBR Only"): "OpenPBR のみ",
    (I18N_CTX, "Resolution"): "解像度",
    (I18N_CTX, "1K ZIP"): "1K ZIP",
    (I18N_CTX, "2K ZIP"): "2K ZIP",
    (I18N_CTX, "Mark as Asset"): "アセットとしてマーク",
    (I18N_CTX, "Sync Catalog"): "カタログ同期",
    (I18N_CTX, "Syncing..."): "同期中...",
    (I18N_CTX, "Refresh ({count})"): "更新 ({count})",
    (I18N_CTX, "Reset Filters"): "フィルターをリセット",
    (I18N_CTX, "Blender Online Access is disabled."): "Blender のオンラインアクセスが無効です。",
    (I18N_CTX, "Enable: Preferences -> System -> Network."): "設定 → システム → ネットワークで有効にしてください。",
    (I18N_CTX, "Materials ({count} shown):"): "マテリアル ({count} 件表示):",
    (I18N_CTX, "Import & Apply ({res})"): "インポートして適用 ({res})",
    (I18N_CTX, "Importing {res}..."): "{res} をインポート中...",
    (I18N_CTX, "Add Only"): "追加のみ",
    (I18N_CTX, "To Asset Browser"): "アセットブラウザへ",
    (I18N_CTX, "4K WebGPU Studio"): "4K WebGPU スタジオ",
    (I18N_CTX, "Web Page"): "Web ページ",
    (I18N_CTX, "Open Local Cache Folder"): "ローカルキャッシュを開く",
    # Preferences
    (I18N_CTX, "Cache Folder"): "キャッシュフォルダ",
    (I18N_CTX, "Default Resolution"): "デフォルト解像度",
    (I18N_CTX, "Multiply AO into Base Color"): "AO をベースカラーに乗算合成",
    (I18N_CTX, "Auto-Calibrate Displacement Height"): "材質ごとに物理ディスプレイスメント高さを自動調整",
    (I18N_CTX, "Displacement Scale"): "ディスプレイスメント倍率",
    (I18N_CTX, "Apply Real-World Physical UV Scale"): "実寸物理 UV スケールを適用",
    (I18N_CTX, "Auto-Mark Imported Materials as Assets"): "インポート時に自動でアセット化",
    # Status messages & update notice
    (I18N_CTX, "Click Sync Catalog to load 850+ CC0 PBR materials."): "「カタログ同期」をクリックして 850+ 件の CC0 PBR マテリアルを読み込みます。",
    (I18N_CTX, "Update v{latest} available (current v{current})"): "新バージョン v{latest} が利用可能（現在 v{current}）",
    (I18N_CTX, "Get Update on LivePBR.com"): "LivePBR.com で更新を確認",
    (I18N_CTX, "Installed Version: v{version}"): "インストール済みバージョン: v{version}",
    (I18N_CTX, "Dismiss Update Notice"): "この更新通知を閉じる",
    (I18N_CTX, "Syncing LivePBR CC0 catalog..."): "LivePBR CC0 カタログを同期中...",
    (I18N_CTX, "Loaded {count} CC0 PBR materials."): "{count} 件の CC0 PBR マテリアルを読み込みました。",
    (I18N_CTX, "Downloading {title} ({res})..."): "{title} ({res}) をダウンロード中...",
    (I18N_CTX, " · Marked as Asset"): " · アセット登録済み",
    (I18N_CTX, "Applied '{name}' to {count} object(s) ({maps} maps){asset}."): "'{name}' を {count} 個のオブジェクトに適用しました（{maps} マップ）{asset}。",
    (I18N_CTX, "Created material '{name}' ({maps} maps){asset}."): "マテリアル '{name}' を作成しました（{maps} マップ）{asset}。",
}

_KO_KR: dict[tuple[str, str], str] = {
    # Color filter items & descriptions
    (I18N_CTX, "All Colors"): "전체 색상",
    (I18N_CTX, "Red"): "빨강",
    (I18N_CTX, "Orange"): "주황",
    (I18N_CTX, "Gold / Yellow"): "골드 / 노랑",
    (I18N_CTX, "Green"): "초록",
    (I18N_CTX, "Teal / Cyan"): "청록 / 시안",
    (I18N_CTX, "Blue"): "파랑",
    (I18N_CTX, "Purple"): "보라",
    (I18N_CTX, "Brown / Wood"): "갈색 / 우드",
    (I18N_CTX, "Beige / Cream"): "베이지 / 크림",
    (I18N_CTX, "White"): "화이트",
    (I18N_CTX, "Gray / Silver"): "그레이 / 실버",
    (I18N_CTX, "Black / Charcoal"): "블랙 / 차콜",
    # Categories
    (I18N_CTX, "All Categories"): "전체 카테고리",
    (I18N_CTX, "Asphalt"): "아스팔트",
    (I18N_CTX, "Brick"): "벽돌",
    (I18N_CTX, "Concrete"): "콘크리트",
    (I18N_CTX, "Fabric"): "패브릭 · 직물",
    (I18N_CTX, "Facade"): "건물 외벽",
    (I18N_CTX, "Food"): "음식",
    (I18N_CTX, "Glass"): "유리",
    (I18N_CTX, "Ground"): "지반 · 지형",
    (I18N_CTX, "Leather"): "가죽",
    (I18N_CTX, "Metal"): "금속",
    (I18N_CTX, "Organic"): "유기체 · 피부",
    (I18N_CTX, "Paint"): "페인트 · 도장",
    (I18N_CTX, "Paper"): "종이 · 벽지",
    (I18N_CTX, "Plants"): "식물",
    (I18N_CTX, "Plaster"): "플라스터 · 회반죽",
    (I18N_CTX, "Plastic"): "플라스틱",
    (I18N_CTX, "Roofing"): "지붕 · 기와",
    (I18N_CTX, "Stone"): "석재",
    (I18N_CTX, "Synthetic"): "합성 소재",
    (I18N_CTX, "Tile"): "타일",
    (I18N_CTX, "Water"): "물",
    (I18N_CTX, "Wood"): "목재",
    # Panel & controls
    (I18N_CTX, "LivePBR CC0 Library"): "LivePBR CC0 라이브러리",
    (I18N_CTX, "Search"): "검색",
    (I18N_CTX, "Category"): "카테고리",
    (I18N_CTX, "Color"): "색상",
    (I18N_CTX, "OpenPBR Only"): "OpenPBR만 보기",
    (I18N_CTX, "Resolution"): "해상도",
    (I18N_CTX, "1K ZIP"): "1K ZIP",
    (I18N_CTX, "2K ZIP"): "2K ZIP",
    (I18N_CTX, "Mark as Asset"): "에셋으로 표시",
    (I18N_CTX, "Sync Catalog"): "카탈로그 동기화",
    (I18N_CTX, "Syncing..."): "동기화 중...",
    (I18N_CTX, "Refresh ({count})"): "새로고침 ({count})",
    (I18N_CTX, "Reset Filters"): "필터 초기화",
    (I18N_CTX, "Blender Online Access is disabled."): "Blender 온라인 액세스가 비활성화되어 있습니다.",
    (I18N_CTX, "Enable: Preferences -> System -> Network."): "환경설정 → 시스템 → 네트워크에서 활성화하세요.",
    (I18N_CTX, "Materials ({count} shown):"): "재질 목록 ({count}개 표시):",
    (I18N_CTX, "Import & Apply ({res})"): "가져오기 및 적용 ({res})",
    (I18N_CTX, "Importing {res}..."): "{res} 가져오는 중...",
    (I18N_CTX, "Add Only"): "추가만",
    (I18N_CTX, "To Asset Browser"): "에셋 브라우저로",
    (I18N_CTX, "4K WebGPU Studio"): "4K WebGPU 스튜디오",
    (I18N_CTX, "Web Page"): "웹 페이지",
    (I18N_CTX, "Open Local Cache Folder"): "로컬 캐시 폴더 열기",
    # Preferences
    (I18N_CTX, "Cache Folder"): "캐시 폴더",
    (I18N_CTX, "Default Resolution"): "기본 해상도",
    (I18N_CTX, "Multiply AO into Base Color"): "AO를 베이스 컬러에 곱하기 혼합",
    (I18N_CTX, "Auto-Calibrate Displacement Height"): "재질별 물리 디스플레이스먼트 높이 자동 보정",
    (I18N_CTX, "Displacement Scale"): "디스플레이스먼트 스케일",
    (I18N_CTX, "Apply Real-World Physical UV Scale"): "실제 물리 크기 UV 스케일 적용",
    (I18N_CTX, "Auto-Mark Imported Materials as Assets"): "가져온 재질을 자동으로 에셋 표시",
    # Status messages & update notice
    (I18N_CTX, "Click Sync Catalog to load 850+ CC0 PBR materials."): "‘카탈로그 동기화’를 클릭하여 850+ CC0 PBR 재질을 불러오세요.",
    (I18N_CTX, "Update v{latest} available (current v{current})"): "새 버전 v{latest} 출시 (현재 v{current})",
    (I18N_CTX, "Get Update on LivePBR.com"): "LivePBR.com에서 업데이트 받기",
    (I18N_CTX, "Installed Version: v{version}"): "설치된 버전: v{version}",
    (I18N_CTX, "Dismiss Update Notice"): "업데이트 알림 닫기",
    (I18N_CTX, "Syncing LivePBR CC0 catalog..."): "LivePBR CC0 카탈로그 동기화 중...",
    (I18N_CTX, "Loaded {count} CC0 PBR materials."): "CC0 PBR 재질 {count}개를 불러왔습니다.",
    (I18N_CTX, "Downloading {title} ({res})..."): "{title} ({res}) 다운로드 중...",
    (I18N_CTX, " · Marked as Asset"): " · 에셋으로 표시됨",
    (I18N_CTX, "Applied '{name}' to {count} object(s) ({maps} maps){asset}."): "'{name}'을(를) 오브젝트 {count}개에 적용했습니다 ({maps}개 맵){asset}.",
    (I18N_CTX, "Created material '{name}' ({maps} maps){asset}."): "재질 '{name}'을(를) 생성했습니다 ({maps}개 맵){asset}.",
}

TRANSLATIONS: dict[str, dict[tuple[str, str], str]] = {
    "zh_HANS": _ZH_HANS,
    "zh_CN": _ZH_HANS,
    "zh_HANT": _ZH_HANT,
    "zh_TW": _ZH_HANT,
    "ja_JP": _JA_JP,
    "ko_KR": _KO_KR,
}


def get_ui_locale_state() -> tuple[str, bool]:
    """Return active Blender UI locale and interface-translation flag for cache invalidation."""
    if bpy is None:
        return ("en_US", False)
    try:
        locale = str(getattr(bpy.app.translations, "locale", "en_US") or "en_US")
        prefs = getattr(bpy.context, "preferences", None)
        view = getattr(prefs, "view", None)
        use_iface = bool(getattr(view, "use_translate_interface", True)) if view is not None else True
        return (locale, use_iface)
    except Exception:
        return ("en_US", False)


def tr(msgid: str, **kwargs: Any) -> str:
    """Translate a UI message inside LivePBR's isolated translation context."""
    text = msgid
    if bpy is not None:
        try:
            text = bpy.app.translations.pgettext_iface(msgid, I18N_CTX)
        except Exception:
            text = msgid
    return text.format(**kwargs) if kwargs else text


def tr_category(cat_id: str, fallback: str = "") -> str:
    """Return the localized display name for a LivePBR material category ID."""
    clean = (cat_id or "").strip().lower()
    canonical = CATEGORY_LABELS.get(clean) or fallback or (clean.capitalize() if clean else "")
    return tr(canonical) if canonical else ""


def tr_color_family(color_id: str) -> str:
    """Return the localized display name for a LivePBR perceptual color family ID."""
    clean = (color_id or "").strip().lower()
    canonical = COLOR_FAMILY_LABELS.get(clean) or (clean.capitalize() if clean else "")
    return tr(canonical) if canonical else ""


def register_translations(module_name: str) -> None:
    if bpy is None:
        return
    try:
        bpy.app.translations.register(module_name, TRANSLATIONS)
    except ValueError:
        bpy.app.translations.unregister(module_name)
        bpy.app.translations.register(module_name, TRANSLATIONS)


def unregister_translations(module_name: str) -> None:
    if bpy is None:
        return
    try:
        bpy.app.translations.unregister(module_name)
    except Exception:
        pass
