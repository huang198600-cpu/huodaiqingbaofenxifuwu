"""
大型制造企业官网招标信息采集器

专门采集大型制造企业（汽车、装备制造等）官网的招标采购信息。

特性：
- 尊重 robots.txt
- 实现速率限制，避免服务器过载
- 自动发现招标板块
- 支持多种页面结构解析
"""
import asyncio
import re
from typing import List, Optional, Dict, Set
from datetime import datetime
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import httpx
from bs4 import BeautifulSoup

from src.collectors.base import BaseCollector
from src.models.tender import TenderInfo, SourceType, IndustryType


class EnterpriseConfig:
    """制造企业配置"""

    def __init__(
        self,
        name: str,
        base_url: str,
        industry: IndustryType,
        tender_paths: List[str],
        encoding: str = "utf-8"
    ):
        self.name = name
        self.base_url = base_url
        self.industry = industry
        self.tender_paths = tender_paths
        self.encoding = encoding


# 目标制造企业列表（大型制造企业官网）- 扩展到100家
TARGET_ENTERPRISES = [
    # ==================== 汽车制造 (25家) ====================
    EnterpriseConfig(
        name="比亚迪",
        base_url="https://www.byd.com",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier", "/purchase", "/tender", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="吉利汽车",
        base_url="https://www.geely.com",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier", "/purchase", "/tender", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="长城汽车",
        base_url="https://www.gwm.com.cn",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="上汽集团",
        base_url="https://www.saicmotor.com",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="一汽集团",
        base_url="https://www.faw.com",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="东风汽车",
        base_url="https://www.dongfengmotor.com",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="广汽集团",
        base_url="https://www.gac.com.cn",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="长安汽车",
        base_url="https://www.changan.com.cn",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="北汽集团",
        base_url="https://www.baicgroup.com.cn",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="奇瑞汽车",
        base_url="https://www.chery.cn",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    # 更多汽车企业
    EnterpriseConfig(
        name="江淮汽车",
        base_url="https://www.jac.com.cn",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="蔚来汽车",
        base_url="https://www.nio.com",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="理想汽车",
        base_url="https://www.lixiang.com",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="小鹏汽车",
        base_url="https://www.xiaopeng.com",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="赛力斯",
        base_url="https://www.seresauto.com",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="零跑汽车",
        base_url="https://www.leapmotor.com",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="哪吒汽车",
        base_url="https://www.hozonauto.com",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="合众新能源",
        base_url="https://www.hozonauto.com",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="威马汽车",
        base_url="https://www.wm-motor.com",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="岚图汽车",
        base_url="https://www.voyah.com",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="极氪汽车",
        base_url="https://www.zeekr.com",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="阿维塔科技",
        base_url="https://www.avatr.com",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="问界AITO",
        base_url="https://www.aito.auto",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="长城汽车坦克",
        base_url="https://www.tank.com.cn",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="魏牌",
        base_url="https://www.wey.com",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="欧拉",
        base_url="https://www.ora.com.cn",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="极狐",
        base_url="https://www.arcfox.com.cn",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="智己汽车",
        base_url="https://www.immotors.com",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="飞凡汽车",
        base_url="https://www.risingauto.com",
        industry=IndustryType.AUTOMOTIVE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),

    # ==================== 装备制造 (20家) ====================
    EnterpriseConfig(
        name="三一重工",
        base_url="https://www.sanygroup.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="中联重科",
        base_url="https://www.zoomlion.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="徐工集团",
        base_url="https://www.xcmg.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="柳工",
        base_url="https://www.liugong.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="山推股份",
        base_url="https://www.shantui.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="厦工股份",
        base_url="https://www.xiagong.com.cn",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="龙工控股",
        base_url="https://www.lonking.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="山河智能",
        base_url="https://www.sunward.com.cn",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="中铁装备",
        base_url="https://www.cregc.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="中铁山桥",
        base_url="https://www.crrsbgc.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="中车时代",
        base_url="https://www.crrcgc.cc",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="中车四方",
        base_url="https://www.ssfy.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="中车长客",
        base_url="https://www.cccar.com.cn",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="特变电工",
        base_url="https://www.tbea.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="西电集团",
        base_url="https://www.xd.com.cn",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="许继电气",
        base_url="https://www.xj-electric.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="平高电气",
        base_url="https://www.pinggaogroup.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="国电南瑞",
        base_url="https://www.sgepri.sgcc.com.cn",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="上海电气",
        base_url="https://www.shanghai-electric.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="东方电气",
        base_url="https://www.dongfang-electric.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="哈尔滨电气",
        base_url="https://www.hptc.com.cn",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),

    # ==================== 家电制造 (15家) ====================
    EnterpriseConfig(
        name="美的集团",
        base_url="https://www.midea.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="格力电器",
        base_url="https://www.gree.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="海尔集团",
        base_url="https://www.haier.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="海信集团",
        base_url="https://www.hisense.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="TCL",
        base_url="https://www.tcl.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="长虹美菱",
        base_url="https://www.changhong.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="格兰仕",
        base_url="https://www.galanz.com.cn",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="奥克斯",
        base_url="https://www.auxgroup.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="志高空调",
        base_url="https://www.chigo.com.cn",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="科龙",
        base_url="https://www.kelon.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="老板电器",
        base_url="https://www Robam.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="方太集团",
        base_url="https://www.fotile.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="帅康",
        base_url="https://www.sacon.com.cn",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="万和",
        base_url="https://www.vand.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="华帝",
        base_url="https://www.vatti.com.cn",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="万家乐",
        base_url="https://www.myhome.com.cn",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),

    # ==================== 新能源/光伏 (15家) ====================
    EnterpriseConfig(
        name="宁德时代",
        base_url="https://www.catl.com",
        industry=IndustryType.NEW_ENERGY,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="隆基绿能",
        base_url="https://www.longi.com",
        industry=IndustryType.PV,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="晶科能源",
        base_url="https://www.jinkosolar.com",
        industry=IndustryType.PV,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="晶澳科技",
        base_url="https://www.jasolar.com",
        industry=IndustryType.PV,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="天合光能",
        base_url="https://www.trinasolar.com",
        industry=IndustryType.PV,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="阿特斯",
        base_url="https://www.canadiansolar.com",
        industry=IndustryType.PV,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="阳光电源",
        base_url="https://www.sungrowpower.com",
        industry=IndustryType.NEW_ENERGY,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="固德威",
        base_url="https://www.goodwe.com",
        industry=IndustryType.PV,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="锦浪科技",
        base_url="https://www.ginlong.com",
        industry=IndustryType.PV,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="科华数据",
        base_url="https://www.kehua.com",
        industry=IndustryType.NEW_ENERGY,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="国轩高科",
        base_url="https://www.gotion.com.cn",
        industry=IndustryType.NEW_ENERGY,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="亿纬锂能",
        base_url="https://www.evebattery.com",
        industry=IndustryType.NEW_ENERGY,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="欣旺达",
        base_url="https://www.sunwoda.com",
        industry=IndustryType.NEW_ENERGY,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="中创新航",
        base_url="https://www.calb.com.cn",
        industry=IndustryType.NEW_ENERGY,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="孚能科技",
        base_url="https://www.farasisenergy.com",
        industry=IndustryType.NEW_ENERGY,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="蜂巢能源",
        base_url="https://www svolt.com.cn",
        industry=IndustryType.NEW_ENERGY,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),

    # ==================== 电子制造 (15家) ====================
    EnterpriseConfig(
        name="京东方",
        base_url="https://www.boe.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="TCL华星",
        base_url="https://www.tcltech.com.cn",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="天马微电子",
        base_url="https://www.tianma.cn",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="维信诺",
        base_url="https://www.visionox.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="立讯精密",
        base_url="https://www.luxshare-ict.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="歌尔股份",
        base_url="https://www.goertek.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="瑞声科技",
        base_url="https://www.aactechnologies.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="舜宇光学",
        base_url="https://www.sunnyoptical.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="水晶光电",
        base_url="https://www.lcr.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="大族激光",
        base_url="https://www.hanslaser.net",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="华工科技",
        base_url="https://www.hgtech.com.cn",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="海康威视",
        base_url="https://www.hikvision.com",
        industry=IndustryType.IT,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="大华股份",
        base_url="https://www.dahuatech.com",
        industry=IndustryType.IT,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="科大讯飞",
        base_url="https://www.iflytek.com",
        industry=IndustryType.IT,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="浪潮信息",
        base_url="https://www.inspur.com",
        industry=IndustryType.IT,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="中科曙光",
        base_url="https://www.sugon.com",
        industry=IndustryType.IT,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),

    # ==================== 化工材料 (10家) ====================
    EnterpriseConfig(
        name="万华化学",
        base_url="https://www.whchem.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="恒力石化",
        base_url="https://www.hengli.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="荣盛石化",
        base_url="https://www.rongsheng.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="桐昆股份",
        base_url="https://www.tongkun.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="恒逸石化",
        base_url="https://www.hengyi.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="东方盛虹",
        base_url="https://www东方-shenghong.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="金发科技",
        base_url="https://www.kingfa.com.cn",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="卫星化学",
        base_url="https://www.starchemical.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="龙蟒佰利",
        base_url="https://www.lomonbillions.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="玲珑轮胎",
        base_url="https://www.linglong.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="赛轮轮胎",
        base_url="https://www.sailuntire.com",
        industry=IndustryType.MANUFACTURING,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),

    # ==================== 医药生物 (10家) ====================
    EnterpriseConfig(
        name="药明康德",
        base_url="https://www.wuxiapptec.com.cn",
        industry=IndustryType.HEALTHCARE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="恒瑞医药",
        base_url="https://www.hengrui.com",
        industry=IndustryType.HEALTHCARE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="迈瑞医疗",
        base_url="https://www.mindray.com",
        industry=IndustryType.HEALTHCARE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="联影医疗",
        base_url="https://www.united-imaging.com",
        industry=IndustryType.HEALTHCARE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="东软医疗",
        base_url="https://www.neusoftmedical.com",
        industry=IndustryType.HEALTHCARE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="威高股份",
        base_url="https://www.weigaogroup.com",
        industry=IndustryType.HEALTHCARE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="鱼跃医疗",
        base_url="https://www.yuyue.com.cn",
        industry=IndustryType.HEALTHCARE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="华大基因",
        base_url="https://www.bgi.com",
        industry=IndustryType.HEALTHCARE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="华兰生物",
        base_url="https://www.hualan.com",
        industry=IndustryType.HEALTHCARE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
    EnterpriseConfig(
        name="康泰生物",
        base_url="https://www.bilivist.com",
        industry=IndustryType.HEALTHCARE,
        tender_paths=["/supplier", "/purchase", "/招标", "/采购"]
    ),
]


class EnterpriseOfficialCollector(BaseCollector):
    """大型制造企业官网招标信息采集器

    设计原则：
    1. 尊重 robots.txt
    2. 实现速率限制（每个域名间隔至少2秒）
    3. 使用合规的 User-Agent
    4. 仅采集公开的招标信息
    """

    # 常见招标板块路径关键词
    TENDER_KEYWORDS = [
        "招标", "采购", "供应商", "supplier", "purchase",
        "tender", "bidding", "procurement", "sourcing"
    ]

    # 招标列表页面特征（用于识别是否是招标列表页）
    TENDER_PAGE_INDICATORS = [
        "招标公告", "采购公告", "中标公告", "招标信息",
        "采购信息", "招标结果", "中标公示", "招标变更"
    ]

    def __init__(
        self,
        enterprises: Optional[List[EnterpriseConfig]] = None,
        delay_seconds: float = 2.0,
        max_pages_per_site: int = 5
    ):
        super().__init__("企业官网")
        self.enterprises = enterprises or TARGET_ENTERPRISES
        self.delay_seconds = delay_seconds
        self.max_pages_per_site = max_pages_per_site

        # HTTP 客户端配置
        self.headers = {
            "User-Agent": "Mozilla/5.0 (compatible; TenderBot/1.0; +https://github.com/tender-bot)",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
        }

        # 速率限制跟踪
        self.last_request_time: Dict[str, datetime] = {}

    async def collect(self) -> List[TenderInfo]:
        """采集所有配置企业的招标信息"""
        all_tenders = []

        async with httpx.AsyncClient(
            timeout=30.0,
            headers=self.headers,
            follow_redirects=True
        ) as client:
            for enterprise in self.enterprises:
                print(f"\n{'='*60}")
                print(f"正在采集: {enterprise.name}")
                print(f"官网: {enterprise.base_url}")
                print(f"{'='*60}")

                # 检查 robots.txt
                if not await self._check_robots_txt(client, enterprise.base_url):
                    print(f"  ⚠️  robots.txt 不允许采集，跳过 {enterprise.name}")
                    continue

                try:
                    # 发现招标板块
                    tender_urls = await self._discover_tender_sections(client, enterprise)

                    if not tender_urls:
                        print(f"  ⚠️  未发现招标板块")
                        continue

                    print(f"  ✅ 发现 {len(tender_urls)} 个招标板块")

                    # 采集招标信息
                    for url in tender_urls:
                        await self._respect_rate_limit(enterprise.base_url)
                        tenders = await self._scrape_tender_page(client, enterprise, url)
                        all_tenders.extend(tenders)

                        # 限制每个站点的页面数量
                        if len(tenders) >= self.max_pages_per_site * 10:
                            break

                except Exception as e:
                    print(f"  ❌ 采集失败: {e}")
                    continue

        print(f"\n{'='*60}")
        print(f"采集完成！共获取 {len(all_tenders)} 条招标信息")
        print(f"{'='*60}")

        return all_tenders

    async def _check_robots_txt(self, client: httpx.AsyncClient, base_url: str) -> bool:
        """检查 robots.txt 是否允许采集

        Returns:
            bool: True 表示允许采集，False 表示不允许
        """
        robots_url = urljoin(base_url, "/robots.txt")

        try:
            response = await client.get(robots_url, timeout=10.0)

            if response.status_code != 200:
                # 没有 robots.txt，默认允许
                return True

            # 解析 robots.txt
            rp = RobotFileParser()
            rp.parse(response.text.splitlines())

            user_agent = self.headers["User-Agent"].split()[0]
            return rp.can_fetch(user_agent, base_url)

        except Exception:
            # 出错时默认允许（保守策略）
            return True

    async def _respect_rate_limit(self, base_url: str):
        """实现速率限制

        对同一域名的请求之间至少间隔 delay_seconds 秒
        """
        domain = urlparse(base_url).netloc

        if domain in self.last_request_time:
            elapsed = (datetime.now() - self.last_request_time[domain]).total_seconds()
            if elapsed < self.delay_seconds:
                await asyncio.sleep(self.delay_seconds - elapsed)

        self.last_request_time[domain] = datetime.now()

    async def _discover_tender_sections(
        self,
        client: httpx.AsyncClient,
        enterprise: EnterpriseConfig
    ) -> List[str]:
        """发现企业官网的招标板块

        策略：
        1. 尝试预定义的常见招标路径
        2. 从首页提取导航链接
        """
        tender_urls = []

        # 1. 尝试预定义路径
        for path in enterprise.tender_paths:
            await self._respect_rate_limit(enterprise.base_url)
            url = urljoin(enterprise.base_url, path)

            try:
                response = await client.head(url, timeout=10.0)

                if response.status_code == 200:
                    tender_urls.append(url)
                    print(f"  ✓ 发现招标板块: {url}")
            except Exception:
                continue

        # 2. 从首页导航中查找
        try:
            await self._respect_rate_limit(enterprise.base_url)
            response = await client.get(enterprise.base_url, timeout=15.0)

            if response.status_code == 200:
                soup = BeautifulSoup(response.text, 'lxml')

                # 查找包含招标关键词的链接
                for link in soup.find_all('a', href=True):
                    href = link.get('href', '')
                    text = link.get_text(strip=True).lower()

                    # 检查链接文本或URL是否包含招标关键词
                    if any(kw in text or kw in href.lower() for kw in self.TENDER_KEYWORDS):
                        full_url = urljoin(enterprise.base_url, href)

                        # 避免重复
                        if full_url not in tender_urls and full_url not in tender_urls:
                            tender_urls.append(full_url)
                            print(f"  ✓ 从导航发现: {full_url}")

        except Exception as e:
            print(f"  ⚠️  解析首页失败: {e}")

        return tender_urls

    async def _scrape_tender_page(
        self,
        client: httpx.AsyncClient,
        enterprise: EnterpriseConfig,
        url: str
    ) -> List[TenderInfo]:
        """采集单个招标页面

        尝试多种页面结构解析策略
        """
        tenders = []

        try:
            response = await client.get(url, timeout=20.0)
            response.encoding = enterprise.encoding or 'utf-8'

            if response.status_code != 200:
                return tenders

            soup = BeautifulSoup(response.text, 'lxml')

            # 策略1: 查找招标列表容器（常见选择器）
            list_selectors = [
                'ul.tender-list',
                'ul.procurement-list',
                'div.tender-list',
                'div.procurement-list',
                'table.tender-table',
                'tbody',
                '.news-list',
                '.notice-list',
            ]

            list_container = None
            for selector in list_selectors:
                list_container = soup.select_one(selector)
                if list_container:
                    break

            if not list_container:
                # 策略2: 直接查找所有链接，过滤招标相关
                all_links = soup.find_all('a', href=True)
                items = []
                for link in all_links:
                    text = link.get_text(strip=True)
                    href = link.get('href', '')

                    # 检查是否是招标标题
                    if self._is_tender_title(text) and len(text) > 10:
                        items.append({
                            'title': text,
                            'url': urljoin(url, href),
                            'element': link
                        })

                # 去重并限制数量
                seen_urls = set()
                for item in items[:20]:  # 最多20条
                    if item['url'] not in seen_urls:
                        seen_urls.add(item['url'])
                        tender = await self._parse_tender_item(
                            enterprise, item, url
                        )
                        if tender and self.validate_tender(tender):
                            tenders.append(tender)

            else:
                # 策略3: 从列表容器中解析
                items = list_container.find_all(['li', 'tr', 'div'])

                for item in items[:20]:  # 最多20条
                    link = item.find('a', href=True)
                    if not link:
                        continue

                    title = link.get_text(strip=True)
                    href = link.get('href', '')

                    if self._is_tender_title(title) and len(title) > 10:
                        tender_info = {
                            'title': title,
                            'url': urljoin(url, href)
                        }

                        # 尝试提取日期
                        date_elem = item.find(['span', 'td', 'div'], class_=re.compile(r'date|time'))
                        if date_elem:
                            tender_info['date_text'] = date_elem.get_text(strip=True)

                        tender = await self._parse_tender_item(
                            enterprise, tender_info, url
                        )
                        if tender and self.validate_tender(tender):
                            tenders.append(tender)

            if tenders:
                print(f"    ✅ 从 {url} 采集到 {len(tenders)} 条")

        except Exception as e:
            print(f"    ⚠️  解析页面失败: {e}")

        return tenders

    def _is_tender_title(self, text: str) -> bool:
        """判断是否是招标标题"""
        text_lower = text.lower()

        # 招标相关关键词
        tender_keywords = [
            "招标", "采购", "中标", "竞标", "询价",
            "tender", "bid", "procurement", "purchase"
        ]

        return any(kw in text_lower for kw in tender_keywords)

    async def _parse_tender_item(
        self,
        enterprise: EnterpriseConfig,
        item: Dict,
        source_page: str
    ) -> Optional[TenderInfo]:
        """解析单条招标信息"""

        try:
            title = item['title']
            url = item['url']

            # 提取日期
            publish_date = datetime.now()
            if 'date_text' in item:
                publish_date = self._parse_date(item['date_text'])

            # 提取截止日期（从标题或URL中）
            deadline = None
            deadline_match = re.search(r'(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?)', title)
            if deadline_match:
                deadline = self._parse_date(deadline_match.group(1))

            # 生成描述
            description = f"来源: {enterprise.name}官网"

            tender = TenderInfo(
                title=title,
                company_name=enterprise.name,
                industry=enterprise.industry,
                source_type=SourceType.OFFICIAL,
                source_url=url,
                publish_date=publish_date,
                deadline=deadline,
                description=description,
                contact_info="详见原链接"
            )

            return tender

        except Exception as e:
            return None

    def _parse_date(self, date_str: str) -> datetime:
        """解析日期字符串"""
        if not date_str:
            return datetime.now()

        # 清理字符串
        date_str = date_str.strip()
        date_str = re.sub(r'[年月]', '-', date_str)
        date_str = date_str.replace('日', '')

        # 常见日期格式
        formats = [
            "%Y-%m-%d",
            "%Y/%m/%d",
            "%Y-%m-%d %H:%M",
            "%Y/%m/%d %H:%M",
            "%m-%d",
            "%m/%d",
        ]

        for fmt in formats:
            try:
                return datetime.strptime(date_str, fmt)
            except:
                continue

        return datetime.now()


async def main():
    """测试采集器"""
    # 只测试前3个企业
    test_enterprises = TARGET_ENTERPRISES[:3]

    collector = EnterpriseOfficialCollector(
        enterprises=test_enterprises,
        delay_seconds=2.0,
        max_pages_per_site=3
    )

    tenders = await collector.collect()

    print(f"\n=== 采集结果 ===")
    for i, tender in enumerate(tenders[:10], 1):
        print(f"\n{i}. {tender.title}")
        print(f"   公司: {tender.company_name}")
        print(f"   行业: {tender.industry.value}")
        print(f"   时间: {tender.publish_date}")
        print(f"   链接: {tender.source_url}")


if __name__ == "__main__":
    asyncio.run(main())
