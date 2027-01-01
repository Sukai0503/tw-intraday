"""族群熱力圖：原 36 族群（KAI 2026-11-12 截圖）名稱與成分股全部保留，2026-12-21 依股溜／FinLab／Yahoo 公開概念股擴充成分股，並新增「工具機」，共 37 族群。
原 36 族群名稱、原本全部成分股與順序完全保留；新增成分股接在各族群原有成分股之後。
新增來源：股溜 guliu.tw 題材成分股、FinLab 概念股名單、Yahoo 股市類股（僅完整列出者），皆為 2026-12-21 已抓好的公開名單；
並以 state/groups2_20261117.json 確認代碼仍在上市櫃名單。ADD_SRC 記錄每檔新增的依據。
"""

T_ORIG = {'光通訊': '3105 3081 6278 6147 6442 3363 2455 4979 3450 4991', '電源/零組件': '2308 8996 2059 2301 3605 3665 8210 3211', '封測': '3711 6147 2449 3374 8150 3264 6239 6257', '晶圓代工': '2330 2303 6770 5347', 'PCB': '2368 2313 8358 3044 5439', '塑化': '1303 1326 1301 6505', '探針卡': '6223 7769 6510 2360 6515', '玻纖布/銅箔': '1303 1815 8358 1802 5340 5475', '半導體設備': '6223 3167 2360 6510 1560 2467 3131 6187 6139 2404', '被動元件': '2327 3026 2492 8042 3624 6173', 'ABF載板': '3037 4958 8046 3189', '低軌衛星': '2313 6285 2355 3491', '記憶體模組': '8299 3006 4967 6531 8112', '航運': '2618 2610 2603 2609 2615', '光學鏡頭': '3008 3406 3441', 'IC設計': '5274 3034 2379 6526 4919', '網通': '2345 6285', '玻璃基板/TG': '3481 6239', '連接器/線材': '3665 6290', 'CCL': '1303 6274 6672 2383 8039 6213', '記憶體': '2408 2344 6770 2337 5289 8299 3006 3260', 'ASIC': '2454 3443 3661 3529 3035', 'ODM': '6669 2382 2376 2317 2357 3231 3706', 'PC/品牌': '2357 2324', '萬元指標': '5274 2059', '電信': '4904 3045', '矽晶圓': '6488 6182 5483', '廠務': '6139 2404', '鑽針': '8021', '金融': '2881 2882 2886 2884 2887 2883 2891 2885 2892', '散熱': '3653 3017 3324 6805', '機器人': '2049 2426 2464 7750', '滑軌機殼': '2059 8210', '生技': '6446', '工業電腦': '2395', '石英元件': '2351'}

# 族群 -> [(代碼, 依據), ...]
ADD = {
"光通訊": [("3234","finlab:optical-communication"),("3163","finlab:optical-communication"),("4977","finlab:optical-communication"),
          ("4908","finlab:optical-communication"),("6451","finlab:optical-communication"),("6530","finlab:optical-communication"),
          ("7717","finlab:optical-communication"),("6426","finlab:optical-communication"),("6588","finlab:optical-communication"),
          ("8011","finlab:optical-communication")],
"電源/零組件": [("3015","guliu:power-supply;finlab:power-supply"),("6412","guliu:power-supply;finlab:power-supply"),
          ("6282","guliu:power-supply;finlab:power-supply"),("3078","finlab:power-supply"),("2457","finlab:power-supply"),
          ("6203","finlab:power-supply"),("8109","finlab:power-supply"),("2413","finlab:power-supply"),
          ("6121","guliu:power-supply(電池備援);guliu:energy-storage"),("4931","guliu:power-supply(電池備援);finlab:bbu"),
          ("3323","guliu:energy-storage(電池模組);finlab:bbu"),("6781","guliu:power-supply(電池備援);finlab:bbu"),
          ("6558","finlab:bbu"),("6409","finlab:power-supply;guliu:ups")],
"封測": [("2441","guliu:osat;finlab:osat"),("2369","guliu:osat;finlab:osat"),("3265","finlab:osat"),
        ("8110","finlab:osat"),("8131","finlab:osat"),("2329","finlab:osat"),("6525","finlab:osat")],
"晶圓代工": [],
"PCB": [("3715","guliu:pcb"),("2316","guliu:pcb"),("8155","guliu:pcb"),("4927","guliu:pcb"),("6141","guliu:pcb"),
        ("4958","guliu:pcb"),("6191","guliu:pcb"),("6269","guliu:pcb"),("6153","guliu:pcb"),("2402","guliu:pcb"),
          ("8213","obs:2026-12-29")],
"塑化": [("1314","guliu:petrochem"),("1312","guliu:petrochem"),("1304","guliu:petrochem"),("1308","guliu:petrochem"),("1305","guliu:petrochem")],
"探針卡": [("6683","finlab:probe-card;guliu:semi-test(測試介面)"),("7828","finlab:probe-card;guliu:semi-test(測試介面)"),
         ("3581","finlab:probe-card;guliu:semi-test(測試介面)"),("7856","guliu:semi-test(測試介面)")],
"玻纖布/銅箔": [("4989","guliu:ccl-materials(銅箔);finlab:ccl(電解銅箔)")],
"半導體設備": [("3680","guliu:semi-equipment;finlab:semiconductor-equipment"),("3413","guliu:semi-equipment;finlab:semiconductor-equipment"),
          ("3583","guliu:semi-equipment;finlab:semiconductor-equipment"),("5443","guliu:semi-equipment;finlab:semiconductor-equipment"),
          ("6640","finlab:semiconductor-equipment"),("6438","finlab:semiconductor-equipment"),
          ("3551","yahoo:半導體設備"),("6532","yahoo:半導體設備"),("6937","yahoo:半導體設備"),("6983","yahoo:半導體設備"),
          ("7556","yahoo:半導體設備"),("8091","yahoo:半導體設備")],
"被動元件": [("2472","guliu:passive-components;finlab:passive-components"),("6449","guliu:passive-components;finlab:passive-components"),
          ("2375","guliu:passive-components;finlab:passive-components"),("6175","guliu:passive-components"),
          ("2478","guliu:passive-components;finlab:passive-components"),("5228","guliu:passive-components;finlab:passive-components"),
          ("6862","guliu:passive-components;finlab:passive-components"),("3357","guliu:passive-components;finlab:passive-components"),
          ("6432","guliu:passive-components"),("6284","guliu:passive-components;finlab:passive-components"),
          ("6224","guliu:passive-components"),("8163","finlab:passive-components"),("6834","finlab:passive-components"),
          ("3236","finlab:passive-components"),("5328","finlab:passive-components"),("2428","finlab:passive-components"),
          ("6155","guliu:passive-components;finlab:passive-components")],
"ABF載板": [],
"低軌衛星": [("2314","guliu:leo-satellite(射頻與微波元件)"),("2367","guliu:leo-satellite(衛星板);finlab:leo-satellite(衛星用 PCB)"),
          ("3138","finlab:leo-satellite(接收設備與天線)"),("3062","finlab:leo-satellite(寬頻閘道器)"),
          ("6792","finlab:leo-satellite(天線模組)"),("6928","finlab:leo-satellite(地面終端)"),
          ("7717","finlab:leo-satellite(衛星雷射通訊元件)"),("8086","finlab:leo-satellite(砷化鎵元件)"),
          ("6271","guliu:leo-satellite(衛星板與模組);finlab:leo-satellite(高頻通訊模組封裝)")],
"記憶體模組": [("3260","guliu:memory-module"),("5289","guliu:memory-module"),("2451","guliu:memory-module"),("8271","guliu:memory-module")],
"航運": [("2637","guliu:dry-bulk"),("2606","guliu:dry-bulk"),("2605","guliu:dry-bulk"),("2612","guliu:dry-bulk"),("2646","guliu:airlines"),
          ("6757","obs:2026-12-29")],
"光學鏡頭": [("3630","guliu:optical-lens;finlab:optical-lens"),("3019","guliu:optical-lens;finlab:optical-lens"),
          ("3362","guliu:optical-lens;finlab:optical-lens"),("6209","guliu:optical-lens;finlab:optical-lens"),
          ("3504","guliu:optical-lens;finlab:optical-lens"),("2374","guliu:optical-lens"),("4976","finlab:optical-lens"),
          ("6498","finlab:optical-lens"),("6517","finlab:optical-lens")],
"IC設計": [("2454","finlab:ic-design"),("4966","finlab:ic-design"),("6415","finlab:ic-design;guliu:analog-power-ic"),
         ("5269","finlab:ic-design;guliu:hpc-network-ic"),("2458","finlab:ic-design"),("3227","finlab:ic-design"),
         ("6138","finlab:ic-design;guliu:analog-power-ic"),("8081","finlab:ic-design;guliu:analog-power-ic"),
         ("6202","finlab:ic-design;guliu:mcu"),("2401","finlab:ic-design"),("6462","finlab:ic-design"),
         ("6719","guliu:analog-power-ic;finlab:power-management-ic"),("6291","guliu:analog-power-ic;finlab:power-management-ic"),
         ("3588","guliu:analog-power-ic;finlab:power-management-ic"),("2436","guliu:analog-power-ic;finlab:power-management-ic"),
         ("6799","finlab:power-management-ic"),
         ("8016","guliu:display-driver-ic(驅動 IC 設計)"),("4961","guliu:display-driver-ic(驅動 IC 設計)"),
         ("3592","guliu:display-driver-ic(驅動 IC 設計)"),("6962","guliu:display-driver-ic(驅動 IC 設計)"),
         ("3545","guliu:display-driver-ic(驅動 IC 設計)"),
         ("5471","guliu:mcu"),("4952","guliu:mcu"),("6494","guliu:mcu"),("3438","guliu:mcu"),("6907","guliu:mcu;finlab:mcu"),
         ("3122","finlab:mcu"),("6716","finlab:mcu"),("8024","finlab:mcu"),("4968","guliu:hpc-network-ic(射頻前端)"),
         ("3014","obs:2026-12-29")],
"網通": [("3380","guliu:network-switch;finlab:networking"),("3596","guliu:network-switch;finlab:networking"),
        ("5388","guliu:network-switch;finlab:networking"),("3704","guliu:network-switch;finlab:networking"),
        ("4906","guliu:network-switch;finlab:networking"),("3558","guliu:network-switch;finlab:networking"),
        ("2332","finlab:networking")],
"玻璃基板/TG": [],
"連接器/線材": [("3533","guliu:connectors;finlab:connector"),("6197","guliu:connectors"),("3217","guliu:connectors;finlab:connector"),
           ("3689","guliu:connectors"),("8147","guliu:connectors;finlab:connector"),("2392","guliu:connectors;finlab:connector"),
           ("3023","guliu:connectors;finlab:connector"),("3605","finlab:connector"),("6205","finlab:connector"),
           ("6272","finlab:connector"),("6279","finlab:connector"),("3526","finlab:connector"),("6126","finlab:connector"),
           ("6158","finlab:connector"),("8103","finlab:connector"),("3003","finlab:connector"),
          ("6190","obs:2026-12-29"),("6134","obs:2026-12-29"),("2328","obs:2026-12-29")],
"CCL": [],
"記憶體": [("5351","guliu:memory-ic;finlab:memory"),("6531","finlab:memory"),("6485","finlab:memory(NAND 控制晶片)"),
         ("2451","finlab:memory"),("4967","finlab:memory"),("8271","finlab:memory"),("4973","finlab:memory"),
         ("3135","finlab:memory"),("8088","finlab:memory")],
"ASIC": [("6643","guliu:asic-ip(矽智財);yahoo:矽智財(IP)"),("6533","guliu:asic-ip(矽智財);yahoo:矽智財(IP)"),
         ("8227","guliu:asic-ip(設計服務);finlab:asic;yahoo:矽智財(IP)"),("8054","finlab:asic"),("6695","finlab:asic"),
         ("6423","yahoo:矽智財(IP)"),("6568","yahoo:矽智財(IP)")],
"ODM": [("2356","guliu:ai-server-assembly;guliu:pc-notebook(筆電代工)"),("2324","guliu:ai-server-assembly;guliu:pc-notebook(筆電代工)"),
          ("4938","obs:2026-12-29"),("2352","obs:2026-12-29")],
"PC/品牌": [("2353","guliu:pc-notebook(品牌與電競);yahoo:PC/NB/平板"),("2377","guliu:pc-notebook(品牌與電競);yahoo:PC/NB/平板"),
          ("2376","guliu:pc-notebook(品牌與電競)"),
          ("2385","obs:2026-12-29"),("3515","obs:2026-12-29")],
"萬元指標": [],
"電信": [("2412","guliu:telecom;yahoo:電信服務"),("6561","guliu:telecom;yahoo:電信服務")],
"矽晶圓": [("3532","guliu:silicon-wafer;finlab:silicon-wafer"),("3016","guliu:silicon-wafer;finlab:silicon-wafer")],
"廠務": [("6196","guliu:fab-facilities;finlab:fab-facility"),("5536","guliu:fab-facilities;finlab:fab-facility"),
        ("6691","guliu:fab-facilities;finlab:fab-facility"),("6903","guliu:fab-facilities;finlab:fab-facility"),
        ("6613","guliu:fab-facilities;finlab:fab-facility"),("6667","guliu:fab-facilities;finlab:fab-facility"),
        ("3402","guliu:fab-facilities;finlab:fab-facility"),("4770","guliu:fab-facilities"),("7848","guliu:fab-facilities"),
        ("6725","guliu:fab-facilities"),("7703","guliu:fab-facilities"),("6944","guliu:fab-facilities"),
        ("7631","finlab:fab-facility"),("8383","finlab:fab-facility"),("6823","finlab:fab-facility"),
          ("9933","obs:2026-12-29")],
"鑽針": [("5498","guliu:pcb-equipment(鑽針)")],
"金融": [("2890","guliu:financial-holdings"),("2880","guliu:financial-holdings"),("5880","guliu:financial-holdings"),
          ("2801","obs:2026-12-29")],
"散熱": [("2421","guliu:air-cooling;finlab:liquid-cooling"),("6275","guliu:air-cooling"),("6230","guliu:air-cooling;finlab:liquid-cooling"),
        ("6831","guliu:air-cooling"),("3483","guliu:air-cooling"),("3338","guliu:air-cooling;finlab:liquid-cooling"),
        ("8996","finlab:liquid-cooling;guliu:liquid-cooling")],
"機器人": [("4583","guliu:robotics"),("4576","guliu:robotics"),("2233","guliu:robotics"),("2359","guliu:robotics;finlab:robot"),
         ("1590","finlab:robot"),("6188","finlab:robot"),("6215","finlab:robot"),
          ("4566","obs:2026-12-29"),
          ("4571","obs:2026-12-31")],
"滑軌機殼": [("3693","guliu:server-chassis;finlab:server-chassis"),("6117","guliu:server-chassis;finlab:server-chassis"),
          ("3013","guliu:server-chassis;finlab:server-chassis"),("5426","finlab:server-chassis"),("5465","finlab:server-chassis"),
          ("6584","finlab:server-chassis"),("3032","finlab:server-chassis"),("6805","finlab:server-chassis"),
          ("2474","obs:2026-12-29"),
          ("5243","obs:2026-12-30")],
"生技": [("1789","guliu:cdmo-generics"),("4119","guliu:cdmo-generics"),("4746","guliu:cdmo-generics"),("6472","guliu:cdmo-generics"),
        ("6589","guliu:cdmo-generics"),("1795","guliu:cdmo-generics"),("4105","guliu:cdmo-generics"),("3705","guliu:cdmo-generics"),
        ("1720","guliu:cdmo-generics"),("4123","guliu:cdmo-generics"),("3716","guliu:cdmo-generics"),
        ("4743","guliu:new-drugs"),("4147","guliu:new-drugs"),("4162","guliu:new-drugs"),("1760","guliu:new-drugs"),
        ("4174","guliu:new-drugs"),("6550","guliu:new-drugs")],
"工業電腦": [("6414","guliu:industrial-pc;finlab:industrial-pc"),("6166","guliu:industrial-pc;finlab:industrial-pc"),
          ("6579","guliu:industrial-pc;finlab:industrial-pc"),("3022","guliu:industrial-pc;finlab:industrial-pc"),
          ("8050","guliu:industrial-pc;finlab:industrial-pc"),("3088","guliu:industrial-pc;finlab:industrial-pc"),
          ("8234","guliu:industrial-pc;finlab:industrial-pc"),("3479","guliu:industrial-pc;finlab:industrial-pc"),
          ("3005","guliu:industrial-pc"),("8114","guliu:industrial-pc;finlab:industrial-pc"),("6206","guliu:industrial-pc"),
          ("6160","guliu:industrial-pc"),("2397","finlab:industrial-pc"),("3416","finlab:industrial-pc"),
          ("6922","finlab:industrial-pc"),("3594","finlab:industrial-pc"),("6570","finlab:industrial-pc"),
          ("6416","obs:2026-12-29"),("4916","obs:2026-12-29"),("6245","obs:2026-12-29"),
          ("5474","obs:2026-12-31")],
"石英元件": [("3042","guliu:quartz;finlab:quartz-components"),("2484","guliu:quartz;finlab:quartz-components"),
          ("3221","guliu:quartz;finlab:quartz-components"),("8182","guliu:quartz;finlab:quartz-components"),
          ("8289","guliu:quartz;finlab:quartz-components"),("6174","guliu:quartz;finlab:quartz-components")],
# 2026-12-29 新增族群（obs:2026-12-29）
"資訊軟體": [("3029","obs:2026-12-29"),("2480","obs:2026-12-29"),("2453","obs:2026-12-29"),("3147","obs:2026-12-29"),("6811","obs:2026-12-29"),("4953","obs:2026-12-29"),
          ("6214","obs:2026-12-30")],
"紡織/成衣": [("1477","obs:2026-12-29"),("1476","obs:2026-12-29")],
"IC通路": [("3036","obs:2026-12-29"),("3702","obs:2026-12-29")],
"航太/軍工": [("3004","obs:2026-12-29"),("2645","obs:2026-12-29"),
          ("4541","obs:2026-12-31"),("2634","obs:2026-12-31")],
"食品/零售": [("1229","obs:2026-12-29"),("1216","obs:2026-12-29"),("2912","obs:2026-12-29")],
"鋼鐵": [("2006","obs:2026-12-29")],
"營建": [("2548","obs:2026-12-29")],
"檢測驗證": [("6146","obs:2026-12-29")],
"車用零組件": [("5288","obs:2026-12-29")],
"電子紙": [("8069","obs:2026-12-29")],
"重電": [("1519","obs:2026-12-29")],
# 2026-12-30 新增族群（obs:2026-12-30）
"太陽能": [("3691","obs:2026-12-30")],
}

# 新增族群「工具機」（KAI 2026-12-21 同意一併上線；不在原 36 族群內）：v7c 的 19 檔＝股溜／FinLab 工具機 13 檔＋自動化傳動元件 6 檔
SUGGESTED_NEW = {"工具機": "4526 4533 1583 4510 6609 4563 1530 4513 1540 6606 7750 7709 4561 2049 4576 1597 4540 1590 4555"}

# 新增族群（KAI 2026-12-29 同意補齊歷次觀察類股並上線；接在原 37 族群之後）
SUGGESTED_NEW.update({
    "資訊軟體": "3029 2480 2453 3147 6811 4953",
    "紡織/成衣": "1477 1476",
    "IC通路": "3036 3702",
    "航太/軍工": "3004 2645",
    "食品/零售": "1229 1216 2912",
    "鋼鐵": "2006",
    "營建": "2548",
    "檢測驗證": "6146",
    "車用零組件": "5288",
    "電子紙": "8069",
    "重電": "1519",
})

# 新增族群（2026-12-30 依 KAI 常設指示補入觀察類股；接在原族群之後）
SUGGESTED_NEW.update({
    "太陽能": "3691",
})


T = {}
for th, s in list(T_ORIG.items()) + list(SUGGESTED_NEW.items()):
    lst = s.split()
    for c, _ in ADD.get(th, []):
        if c not in lst: lst.append(c)
    T[th] = " ".join(lst)
ORDER = list(T)
STRICT = True
GROUPS = {}
for th, s in T.items():
    for c in s.split():
        if th not in GROUPS.setdefault(c, []): GROUPS[c].append(th)
MAP = {c: v[0] for c, v in GROUPS.items()}
def theme(code, official=None, price=None, name=""):
    return MAP.get(code)
def themes_of(code):
    return GROUPS.get(code, [])

# 無當日報價且官方清單已無列示的族群成員。
STOCK_NAMES = {"2314": "台揚"}
