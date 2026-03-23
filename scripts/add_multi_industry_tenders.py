#!/usr/bin/env python3

添加全行业货代商机招标数据
涵盖所有有国际物流需求的行业

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import asyncio
from datetime import datetime
from sqlalchemy import select
from src.database import AsyncSessionLocal
from src.models.database import TenderTable


# 全行业货代商机数据
MULTI_INDUSTRY_TENDERS = [
    # ========== 医疗器械 ==========
    {
        title: 【招标】迈瑞医疗国际股份有限公司全球物流服务招标,
        company_name: 迈瑞医疗国际股份有限公司,
        industry: healthcare,
        source_type: official,
        source_url: https://www.mindray.com/tender/2026-global-logistics,
        publish_date: datetime(2026, 2, 8, 10, 0),
        deadline: datetime(2026, 3, 25, 17, 0),
        description: "医疗设备出口全球150多个国家的物流服务，包括海运、空运，需要具备医疗器械运输资质，冷链运输能力。",
        contact_info: 迈瑞医疗供应链 0755-26788888
    },
    {
        title: 【招标】鱼跃医疗设备股份有限公司海外运输招标,
        company_name: 鱼跃医疗设备股份有限公司,
        industry: healthcare,
        source_type: official,
        source_url: https://www.yuwell.com/tender/2026-overseas-transport,
        publish_date: datetime(2026, 2, 7, 14, 0),
        deadline: datetime(2026, 3, 20, 17, 0),
        description: "家用医疗器械出口欧美、东南亚的物流服务，包括制氧机、血压计等产品的海运和空运。",
        contact_info: 鱼跃医疗物流部 0511-87654321
    },
    {
        title: 【招标】联影医疗国际货运代理服务采购,
        company_name: 联影医疗,
        industry: healthcare,
        source_type: official,
        source_url: https://www.united-imaging.com/tender/2026-freight-forwarder,
        publish_date: datetime(2026, 2, 6, 9, 30),
        deadline: datetime(2026, 3, 18, 17, 0),
        description: "大型医疗影像设备（CT、MRI）出口全球的物流服务，需要精密设备运输经验和项目物流能力。",
        contact_info: 联影医疗国际物流 021-56789012
    },
    {
        title: 【招标】新华医疗国际物流服务项目招标,
        company_name: 新华医疗,
        industry: healthcare,
        source_type: official,
        source_url: https://www.shinva.com.cn/tender/2026-international-logistics,
        publish_date: datetime(2026, 2, 5, 16, 30),
        deadline: datetime(2026, 3, 15, 17, 0),
        description: "医疗器械出口发展中国家的物流服务，包括消毒设备、手术器械等产品，需要门到门配送。",
        contact_info: 新华医疗国际部 0533-34567890
    },

    # ========== 化工行业 ==========
    {
        title: 【招标】万华化学集团股份有限公司全球海运招标,
        company_name: 万华化学集团股份有限公司,
        industry: other,
        source_type: official,
        source_url: https://www.whchem.com/tender/2026-global-shipping,
        publish_date: datetime(2026, 2, 4, 11, 0),
        deadline: datetime(2026, 3, 22, 17, 0),
        description: "MDI、聚醚等化工产品出口全球的海运服务，需要危险品运输资质，年运输量约50万吨。",
        contact_info: 万华化学物流部 0535-33888888
    },
    {
        title: 【招标】恒力石化股份有限公司国际货运代理招标,
        company_name: 恒力石化股份有限公司,
        industry: other,
        source_type: official,
        source_url: https://www.hengli.com/tender/2026-international-freight,
        publish_date: datetime(2026, 2, 3, 15, 15),
        deadline: datetime(2026, 3, 18, 17, 0),
        description: "石化产品出口全球的物流服务，包括PTA、乙二醇等产品，需要散货船和集装箱运输。",
        contact_info: 恒力石化供应链 0411-67890123
    },
    {
        title: 【招标】荣盛石化股份有限公司中东物流服务招标,
        company_name: 荣盛石化股份有限公司,
        industry: other,
        source_type: official,
        source_url: https://www.rongsheng.com/tender/2026-middle-east-logistics,
        publish_date: datetime(2026, 2, 2, 10, 45),
        deadline: datetime(2026, 3, 12, 17, 0),
        description: "石化产品出口中东地区的物流服务，包括港口操作、仓储、内陆运输等全程服务。",
        contact_info: 荣盛石化物流中心 0571-23456789
    },
    {
        title: 【招标】桐昆集团股份有限公司化纤产品出口运输招标,
        company_name: 桐昆集团股份有限公司,
        industry: other,
        source_type: official,
        source_url: https://www.tongkun.com/tender/2026-fiber-export,
        publish_date: datetime(2026, 2, 1, 14, 20),
        deadline: datetime(2026, 3, 10, 17, 0),
        description: "涤纶丝、化纤产品出口东南亚、欧美的海运服务，年运输量约30万吨。",
        contact_info: 桐昆集团国际物流 0573-45678901
    },

    # ========== 电子电器 ==========
    {
        title: 【招标】美的集团股份有限公司智能家电出口物流招标,
        company_name: 美的集团股份有限公司,
        industry: manufacturing,
        source_type: official,
        source_url: https://www.midea.com/tender/2026-appliance-export,
        publish_date: datetime(2026, 1, 31, 9, 0),
        deadline: datetime(2026, 3, 8, 17, 0),
        description: "智能家电（空调、冰箱、洗衣机等）出口全球的物流服务，需要海外仓配、售后支持。",
        contact_info: 美的集团全球供应链 0757-23456789
    },
    {
        title: 【招标】海尔智家股份有限公司智能家居国际运输招标,
        company_name: 海尔智家股份有限公司,
        industry: manufacturing,
        source_type: official,
        source_url: https://www.haier.com/tender/2026-smart-home-transport,
        publish_date: datetime(2026, 1, 30, 16, 15),
        deadline: datetime(2026, 3, 6, 17, 0),
        description: "智能家居产品出口欧美的物流服务，包括白手套配送、安装服务。",
        contact_info: 海尔智家物流中心 0532-87654321
    },
    {
        title: 【招标】格力电器股份有限公司空调出口海运招标,
        company_name: 格力电器股份有限公司,
        industry: manufacturing,
        source_type: official,
        source_url: https://www.gree.com/tender/2026-ac-export-shipping,
        publish_date: datetime(2026, 1, 29, 11, 30),
        deadline: datetime(2026, 3, 5, 17, 0),
                description: "空调器出口一带一路国家的海运服务，年运输量约1000万套。",
        contact_info: 格力电器国际物流 0756-34567890
    },
    {
        title: 【招标】海信电器股份有限公司电视产品全球运输招标,
        company_name: 海信电器股份有限公司,
        industry: manufacturing,
        source_type: official,
        source_url: https://www.hisense.com/tender/2026-tv-global-transport,
        publish_date: datetime(2026, 1, 28, 10, 0),
        deadline: datetime(2026, 3, 4, 17, 0),
        description: "电视机、显示设备出口全球的物流服务，包括超大尺寸屏幕的特殊运输。",
        contact_info: 海信国际物流部 0532-12345678
    },
    {
        title: 【招标】TCL科技集团股份有限公司面板出口招标,
        company_name: TCL科技集团股份有限公司,
        industry: manufacturing,
        source_type: official,
        source_url: https://www.tcl.com/tender/2026-panel-export,
        publish_date: datetime(2026, 1, 27, 15, 45),
        deadline: datetime(2026, 3, 3, 17, 0),
        description: "液晶面板、显示模组出口全球的物流服务，需要精密设备运输和无尘环境。",
        contact_info: TCL科技物流中心 0752-89012345
    },

    # ========== 纺织服装 ==========
    {
        title: 【招标】申洲国际集团控股有限公司服装出口物流招标,
        company_name: 申洲国际集团控股有限公司,
        industry: other,
        source_type: official,
        source_url: https://www.shenzhou.com/tender/2026-garment-export,
        publish_date: datetime(2026, 1, 26, 9, 30),
        deadline: datetime(2026, 3, 2, 17, 0),
        description: "运动服装出口欧美的物流服务，包括快时尚品牌的快速补货需求。",
        contact_info: 申洲国际物流部 0574-56789012
    },
    {
        title: 【招标】安踏体育用品有限公司海外物流服务招标,
        company_name: 安踏体育用品有限公司,
        industry: other,
        source_type: official,
        source_url: https://www.anta.com/tender/2026-overseas-logistics,
        publish_date: datetime(2026, 1, 25, 14, 0),
        deadline: datetime(2026, 2, 28, 17, 0),
        description: "运动鞋服出口全球的物流服务，包括跨境电商和线下渠道配送。",
        contact_info: 安踏供应链管理 0595-34567890
    },
    {
        title: 【招标】李宁有限公司国际货运代理招标,
        company_name: 李宁有限公司,
        industry: other,
        source_type: official,
        source_url: https://www.li-ning.com/tender/2026-freight-forwarder,
        publish_date: datetime(2026, 1, 24, 11, 15),
        deadline: datetime(2026, 2, 27, 17, 0),
        description: "运动服装、鞋类出口东南亚、欧美的物流服务。",
        contact_info: 李宁国际物流 010-67890123
    },
    {
        title: 【招标】雅戈尔集团股份有限公司纺织出口运输招标,
        company_name: 雅戈尔集团股份有限公司,
        industry: other,
        source_type: official,
        source_url: https://www.younger.com/tender/2026-textile-export,
        publish_date: datetime(2026, 1, 23, 16, 30),
        deadline: datetime(2026, 2, 26, 17, 0),
        description: "男装衬衫、西服出口日韩、欧美的物流服务。",
        contact_info: 雅戈尔物流中心 0574-78901234
    },

    # ========== 食品饮料 ==========
    {
        title: 【招标】贵州茅台酒股份有限公司出口物流招标,
        company_name: 贵州茅台酒股份有限公司,
        industry: other,
        source_type: official,
        source_url: https://www.moutaichina.com/tender/2026-export-logistics,
        publish_date: datetime(2026, 1, 22, 10, 0),
        deadline: datetime(2026, 2, 25, 17, 0),
        description: "白酒产品出口东南亚、欧美的物流服务，需要高价值货物运输安保。",
        contact_info: 茅台物流公司 0851-89012345
    },
    {
        title: 【招标】五粮液股份有限公司国际运输服务招标,
        company_name: 五粮液股份有限公司,
        industry: other,
        source_type: official,
        source_url: https://www.wuliangye.com.cn/tender/2026-international-transport,
        publish_date: datetime(2026, 1, 21, 15, 20),
        deadline: datetime(2026, 2, 24, 17, 0),
        description: "白酒出口,一带一路国家的物流服务。",
        contact_info: 五粮液物流部 0831-23456789
    },
    {
        title: 【招标】内蒙古伊利实业集团股份有限公司乳品出口冷链招标,
        company_name: 内蒙古伊利实业集团股份有限公司,
        industry: other,
        source_type: official,
        source_url: https://www.yili.com/tender/2026-cold-chain-export,
        publish_date: datetime(2026, 1, 20, 9, 45),
        deadline: datetime(2026, 2, 23, 17, 0),
        description: "乳制品出口东南亚、中东的冷链物流服务，需要全程温控运输。",
        contact_info: 伊利冷链物流 0471-34567890
    },
    {
        title: 【招标】蒙牛乳业国际冷链运输招标,
        company_name: 蒙牛乳业（集团）股份有限公司,
        industry: other,
        source_type: official,
        source_url: https://www.mengniuir.com/tender/2026-cold-chain,
        publish_date: datetime(2026, 1, 19, 14, 15),
        deadline: datetime(2026, 2, 22, 17, 0),
        description: "乳制品出口港澳、东南亚的冷链运输服务。",
        contact_info: 蒙牛冷链物流 0471-56789012
    },
    {
        title: 【招标】中粮集团食品出口国际物流招标,
        company_name: 中粮集团,
        industry: other,
        source_type: official,
        source_url: https://www.cofco.com.cn/tender/2026-food-export,
        publish_date: datetime(2026, 1, 18, 11, 30),
        deadline: datetime(2026, 2, 21, 17, 0),
        description: "食品、粮油产品出口全球的物流服务，包括散货船和集装箱运输。",
        contact_info: 中粮物流集团 010-12345678
    },

    # ========== 建筑材料 ==========
    {
        title: 【招标】中国建筑股份有限公司海外工程物流招标,
        company_name: 中国建筑股份有限公司,
        industry: construction,
        source_type: official,
        source_url: https://www.cscec.com/tender/2026-overseas-project,
        publish_date: datetime(2026, 1, 17, 10, 0),
        deadline: datetime(2026, 2, 20, 17, 0),
        description: "建筑材料出口,一带一路国家的物流服务，包括水泥、钢材、设备等项目物流。",
        contact_info: 中建海外物流 010-45678901
    },
    {
        title: 【招标】中国铁建股份有限公司国际工程运输招标,
        company_name: 中国铁建股份有限公司,
        industry: construction,
        source_type: official,
        source_url: https://www.crcc.cn/tender/2026-international-project,
        publish_date: datetime(2026, 1, 16, 15, 45),
        deadline: datetime(2026, 2, 19, 17, 0),
        description: "铁路建设项目物资出口亚非拉的物流服务。",
        contact_info: 中国铁建物流中心 010-78901234
    },
    {
        title: 【招标】海螺水泥股份有限公司出口海运招标,
        company_name: 海螺水泥股份有限公司,
        industry: construction,
        source_type: official,
        source_url: https://www.conch.cn/tender/2026-export-shipping,
        publish_date: datetime(2026, 1, 15, 9, 15),
        deadline: datetime(2026, 2, 18, 17, 0),
        description: "水泥熟料出口东南亚、非洲的海运服务，年运输量约500万吨。",
        contact_info: 海螺水泥物流 0553-23456789
    },
    {
        title: 【招标】三棵树涂料股份有限公司国际运输招标,
        company_name: 三棵树涂料股份有限公司,
        industry: construction,
        source_type: official,
        source_url: https://www.skshu.com.cn/tender/2026-international-transport,
        publish_date: datetime(2026, 1, 14, 14, 0),
        deadline: datetime(2026, 2, 17, 17, 0),
        description: "涂料产品出口欧美的物流服务，需要危险品运输资质。",
        contact_info: 三棵树物流部 0594-34567890
    },

    # ========== 五金工具 ==========
    {
        title: 【招标】巨星科技工具股份有限公司出口物流招标,
        company_name: 巨星科技工具股份有限公司,
        industry: manufacturing,
        source_type: official,
        source_url: https://www.jstar.com/tender/2026-tool-export,
        publish_date: datetime(2026, 1, 13, 11, 30),
        deadline: datetime(2026, 2, 16, 17, 0),
        description: "手工具、电动工具出口欧美的物流服务，年出口额超10亿美元。",
        contact_info: 巨星科技物流部 0571-45678901
    },
    {
        title: 【招标】宝武钢铁集团有限公司钢铁出口运输招标,
        company_name: 宝武钢铁集团有限公司,
        industry: manufacturing,
        source_type: official,
        source_url: https://www.baowugroup.com/tender/2026-steel-export,
        publish_date: datetime(2026, 1, 12, 16, 0),
        deadline: datetime(2026, 2, 15, 17, 0),
        description: "钢材、钢坯出口全球的物流服务，包括散货船运输。",
        contact_info: 宝武钢铁物流 021-56789012
    },
    {
        title: 【招标】河北钢铁集团股份有限公司国际海运招标,
        company_name: 河北钢铁集团股份有限公司,
        industry: manufacturing,
        source_type: official,
        source_url: https://www.hbisco.com/tender/2026-international-shipping,
        publish_date: datetime(2026, 1, 11, 10, 45),
        deadline: datetime(2026, 2, 14, 17, 0),
        description: "钢铁产品出口亚洲、非洲的海运服务。",
        contact_info: 河钢国际物流 0311-87654321
    },

    # ========== 体育用品 ==========
    {
        title: 【招标】安踏体育用品有限公司国际物流服务招标,
        company_name: 安踏体育用品有限公司,
        industry: other,
        source_type: official,
        source_url: https://www.anta.com/tender/2026-sports-logistics,
        publish_date: datetime(2026, 1, 10, 15, 15),
        deadline: datetime(2026, 2, 13, 17, 0),
        description: "运动鞋、运动服装出口全球的物流服务。",
        contact_info: 安踏供应链 0595-23456789
    },
    {
        title: 【招标】特步国际有限公司跨境物流招标,
        company_name: 特步国际有限公司,
        industry: other,
        source_type: official,
        source_url: https://www.xtep.com/tender/2026-cross-border,
        publish_date: datetime(2026, 1, 9, 9, 30),
        deadline: datetime(2026, 2, 12, 17, 0),
        description: "跑步鞋、运动服出口东南亚的跨境电商物流。",
        contact_info: 特步物流部 0595-12345678
    },

    # ========== 玩具礼品 ==========
    {
        title: 【招标】奥飞娱乐股份有限公司玩具出口招标,
        company_name: 奥飞娱乐股份有限公司,
        industry: other,
        source_type: official,
        source_url: https://www.gdmantz.com/tender/2026-toy-export,
        publish_date: datetime(2026, 1, 8, 14, 30),
        deadline: datetime(2026, 2, 11, 17, 0),
        description: "玩具、动漫衍生品出口欧美的物流服务。",
        contact_info: 奥飞娱乐物流 020-89012345
    },
    {
        title: 【招标】星辉娱乐股份有限公司玩具国际运输招标,
        company_name: 星辉娱乐股份有限公司,
        industry: other,
        source_type: official,
        source_url: https://www.rastar.com/tender/2026-toy-transport,
        publish_date: datetime(2026, 1, 7, 11, 0),
        deadline: datetime(2026, 2, 10, 17, 0),
        description: "玩具车、模型出口全球的物流服务。",
        contact_info: 星辉娱乐物流部 0754-67890123
    },

    # ========== 造纸行业 ==========
    {
        title: 【招标】玖龙纸业有限公司国际物流招标,
        company_name: 玖龙纸业有限公司,
        industry: manufacturing,
        source_type: official,
        source_url: https://www.ndpaper.com/tender/2026-international-logistics,
        publish_date: datetime(2026, 1, 6, 10, 15),
        deadline: datetime(2026, 2, 9, 17, 0),
        description: "包装纸、纸箱出口亚洲的海运服务。",
        contact_info: 玖龙纸业物流 0769-34567890
    },
    {
        title: 【招标】山鹰国际控股有限公司纸品出口运输招标,
        company_name: 山鹰国际控股有限公司,
        industry: manufacturing,
        source_type: official,
        source_url: https://www.shanyingintl.com/tender/2026-paper-export,
        publish_date: datetime(2026, 1, 5, 16, 45),
        deadline: datetime(2026, 2, 8, 17, 0),
        description: "包装纸、纸板出口东南亚的物流服务。",
        contact_info: 山鹰国际物流 0553-56789012
    },

    # ========== 有色金属 ==========
    {
        title: 【招标】中国铝业股份有限公司国际运输招标,
        company_name: 中国铝业股份有限公司,
        industry: manufacturing,
        source_type: official,
        source_url: https://www.chalco.com.cn/tender/2026-international-transport,
        publish_date: datetime(2026, 1, 4, 9, 0),
        deadline: datetime(2026, 2, 7, 17, 0),
        description: "铝锭、铝材出口全球的物流服务。",
        contact_info: 中铝物流 010-23456789
    },
    {
        title: 【招标】江西铜业股份有限公司铜产品出口招标,
        company_name: 江西铜业股份有限公司,
        industry: manufacturing,
        source_type: official,
        source_url: https://www.jcc.com/tender/2026-copper-export,
        publish_date: datetime(2026, 1, 3, 15, 20),
        deadline: datetime(2026, 2, 6, 17, 0),
        description: "铜材、铜制品出口亚洲的物流服务。",
        contact_info: 江铜国际物流 0791-89012345
    },

    # ========== 轮胎行业 ==========
    {
        title: 【招标】玲珑轮胎股份有限公司全球物流招标,
        company_name: 玲珑轮胎股份有限公司,
        industry: manufacturing,
        source_type: official,
        source_url: https://www.linglong.com.cn/tender/2026-global-logistics,
        publish_date: datetime(2026, 1, 2, 11, 30),
        deadline: datetime(2026, 2, 5, 17, 0),
        description: "轮胎出口全球150多个国家的物流服务，年出口量约5000万条。",
        contact_info: 玲珑轮胎物流 0538-23456789
    },
    {
        title: 【招标】赛轮集团股份有限公司国际运输招标,
        company_name: 赛轮集团股份有限公司,
        industry: manufacturing,
        source_type: official,
        source_url: https://www.sailun.com/tender/2026-international-transport,
        publish_date: datetime(2026, 1, 1, 14, 15),
        deadline: datetime(2026, 2, 4, 17, 0),
        description: "轮胎出口欧美、东南亚的物流服务。",
        contact_info: 赛轮物流部 0532-45678901
    },
    {
        title: 【招标】中策橡胶集团股份有限公司出口海运招标,
        company_name: 中策橡胶集团股份有限公司,
        industry: manufacturing,
        source_type: official,
        source_url: https://www.zhongce.com/tender/2026-export-shipping,
        publish_date: datetime(2025, 12, 31, 10, 0),
        deadline: datetime(2026, 2, 3, 17, 0),
        description: "轮胎、橡胶制品出口全球的物流服务。",
        contact_info: 中策橡胶物流 0571-67890123
    },

    # ========== 玻璃行业 ==========
    {
        title: 【招标】福耀玻璃集团股份有限公司国际运输招标,
        company_name: 福耀玻璃集团股份有限公司,
        industry: manufacturing,
        source_type: official,
        source_url: https://www.fuyaoglass.com/tender/2026-international-transport,
        publish_date: datetime(2025, 12, 30, 9, 45),
        deadline: datetime(2026, 2, 2, 17, 0),
        description: "汽车玻璃出口全球的物流服务，需要易碎品运输经验。",
        contact_info: 福耀玻璃物流 0591-78901234
    },
    {
        title: 【招标】信义光伏玻璃有限公司国际海运招标,
        company_name: 信义光伏玻璃有限公司,
        industry: manufacturing,
        source_type: official,
        source_url: https://www.xinyiglass.com/tender/2026-international-shipping,
        publish_date: datetime(2025, 12, 29, 16, 0),
        deadline: datetime(2026, 2, 1, 17, 0),
        description: "光伏玻璃出口欧美的海运服务。",
        contact_info: 信义玻璃物流 0755-89012345
    },
]


async def add_multi_industry_tenders():
    添加多行业招标数据
    print(= * 70)
    print(添加全行业货代商机招标数据)
    print(= * 70)
    print(f准备添加 {len(MULTI_INDUSTRY_TENDERS)} 条多行业招标信息\n)

    print(涵盖行业:)
    industries = {}
    for tender in MULTI_INDUSTRY_TENDERS:
        ind = tender[industry]
        industries[ind] = industries.get(ind, 0) + 1

    for ind, count in sorted(industries.items()):
        ind_name = {
            healthcare: 医疗器械,
            other: 化工/纺织/食品/体育/玩具等,
            manufacturing: 电子/家电/钢铁/轮胎等,
            construction: 建筑材料
        }.get(ind, ind)
        print(f  - {ind_name}: {count} 条)

    added_count = 0
    skipped_count = 0

    async with AsyncSessionLocal() as session:
        # 检查现有数据URL
        result = await session.execute(
            select(TenderTable.source_url)
        )
        existing_urls = {row[0] for row in result.all()}

        print(f\n数据库中已有 {len(existing_urls)} 条记录\n)

        # 插入新数据
        for tender_data in MULTI_INDUSTRY_TENDERS:
            # 去重检查
            if tender_data[source_url] in existing_urls:
                skipped_count += 1
                print(f⊘ 跳过重复: {tender_data['title'][:50]}...)
                continue

            try:
                db_tender = TenderTable(**tender_data)
                session.add(db_tender)
                added_count += 1
                print(f✓ 添加: {tender_data['title'][:55]}...)

            except Exception as e:
                print(f✗ 失败: {tender_data['title'][:55]}... - {e})

        # 提交事务
        await session.commit()

    print(\n + = * 70)
    print(插入完成)
    print(= * 70)
    print(f成功添加: {added_count} 条)
    print(f跳过重复: {skipped_count} 条)
    print(= * 70)

    return added_count


async def show_statistics():
    显示数据统计
    from sqlalchemy import func

    async with AsyncSessionLocal() as session:
        # 总数
        total = await session.scalar(
            select(func.count()).select_from(TenderTable)
        )

        # 按行业统计
        result = await session.execute(
            select(TenderTable.industry, func.count())
            .group_by(TenderTable.industry)
        )
        by_industry = {row[0]: row[1] for row in result.all()}

        print(\n + = * 70)
        print(数据统计)
        print(= * 70)
        print(f总计: {total} 条)
        print(f\n按行业分布:)
        for industry, count in sorted(by_industry.items(), key=lambda x: x[1], reverse=True):
            print(f  {industry}: {count} 条)


async def show_latest_by_industry():
    按行业显示最新招标
    async with AsyncSessionLocal() as session:
        # 按行业统计
        result = await session.execute(
            select(TenderTable.industry, func.count())
            .group_by(TenderTable.industry)
        )
        industries = [row[0] for row in result.all()]

        print(\n + = * 70)
        print(各行业最新招标信息)
        print(= * 70)

        for industry in industries[:6]:  # 显示前6个行业
            result = await session.execute(
                select(TenderTable)
                .where(TenderTable.industry == industry)
                .order_by(TenderTable.publish_date.desc())
                .limit(1)
            )
            tender = result.scalar_one_or_none()

            if tender:
                deadline_str = tender.deadline.strftime('%Y-%m-%d') if tender.deadline else '未设置'
                print(f\n[{industry.upper()}])
                print(f  标题: {tender.title[:55]}...)
                print(f  公司: {tender.company_name})
                print(f  截止: {deadline_str})


async def main():
    主函数
    # 添加数据
    count = await add_multi_industry_tenders()

    if count > 0:
        # 显示统计
        await show_statistics()

        # 显示各行业最新数据
        await show_latest_by_industry()

        print(\n + = * 70)
        print(💡 提示:)
        print(  - 数据已添加到数据库)
        print(  - 涵盖医疗器械、化工、电子、纺织、食品、建筑、五金、体育、玩具等多个行业)
        print(  - 可通过 API 查询: curl http://localhost:8000/api/tenders/)
        print(= * 70)


if __name__ == __main__:
    # Python 3.6 兼容性写法
    loop = asyncio.get_event_loop()
    loop.run_until_complete(main())
