"""公司行业分类器 - 根据公司名称自动判断行业"""
import re
from typing import Optional


# 行业关键词映射
INDUSTRY_KEYWORDS = {
    '汽车制造': [
        '比亚迪', 'BYD', '长安', '东风', '一汽', '上汽', '广汽', '北汽',
        '吉利', '长城', '奇瑞', '江淮', '宇通', '金龙', '中通',
        '特斯拉', 'Tesla', '奔驰', 'BMW', '宝马', '奥迪', 'Audi',
        '丰田', 'Toyota', '本田', 'Honda', '日产', 'Nissan',
        '现代', 'Hyundai', '起亚', 'Kia', '福特', 'Ford',
        '大众', 'Volkswagen', '沃尔沃', 'Volvo', '汽车', '汽配',
        '整车', '客车', '货车', '轿车', 'SUV', '新能源车'
    ],
    '电子制造': [
        '华为', '小米', 'OPPO', 'VIVO', '联想', 'Lenovo', '戴尔', 'Dell',
        '惠普', 'HP', '苹果', 'Apple', '三星', 'Samsung',
        '索尼', 'Sony', 'LG', 'TCL', '海信', '创维', '康佳',
        '京东方', 'BOE', '富士康', 'Foxconn', '和硕', '台积电',
        '中芯国际', 'SMIC', '半导体', '芯片', '集成电路',
        '电子', '电器', '通讯', '通信', '智能', '科技'
    ],
    '物流运输': [
        '顺丰', 'SF', 'FedEx', 'UPS', 'DHL', '申通', '中通', '圆通',
        '韵达', '百世', '邮政', 'EMS', '德邦', '安能', '天地华宇',
        '马士基', 'Maersk', '中远海运', 'COSCO', '达飞', 'CMA',
        '赫伯罗特', 'Hapag-Lloyd', '地中海航运', 'MSC',
        '招商局物流', '招商局', '中外运', '中集集团', '中海集装箱',
        '中海集运', '东方海外', '中海', '中海运',
        '物流', '运输', '货运', '快递', '供应链', '仓储',
        '配送', '航运', '海运', '空运', '铁运', '集装箱'
    ],
    '化工能源': [
        '中石化', 'Sinopec', '中石油', 'PetroChina', '中海油', 'CNOOC',
        '壳牌', 'Shell', '埃克森美孚', 'ExxonMobil', 'BP',
        '巴斯夫', 'BASF', '陶氏', 'Dow', '杜邦', 'DuPont',
        '化工', '石化', '石油', '天然气', '能源', '化学',
        '塑料', '橡胶', '涂料', '化肥', '农药'
    ],
    '医药生物': [
        '国药', '华润医药', '上药', '广药', '云南白药', '同仁堂',
        '恒瑞', '石药', '扬子江', '修正药业', '哈药', '复星医药',
        '辉瑞', 'Pfizer', '罗氏', 'Roche', '诺华', 'Novartis',
        '强生', 'J&J', '默克', 'Merck', '拜耳', 'Bayer',
        '医药', '制药', '生物', '疫苗', '医疗', '健康',
        '生命科学', '诊断', '试剂'
    ],
    '食品饮料': [
        '茅台', '五粮液', '剑南春', '泸州老窖', '汾酒', '洋河',
        '可口可乐', 'Coca-Cola', '百事', 'Pepsi', '康师傅',
        '统一', '娃哈哈', '农夫山泉', '怡宝', '红牛', '王老吉',
        '双汇', '雨润', '得利斯', '新希望', '温氏', '益海嘉里',
        '食品', '饮料', '乳业', '调味品', '酒', '烟草',
        '餐饮', '酒店', '旅游'
    ],
    '建筑工程': [
        '中建', '中交', '中铁', '中电建', '能建', '中冶',
        '万科', '恒大', '碧桂园', '保利', '融创', '绿地',
        '华润置地', '中海', '华夏幸福', '招商蛇口',
        '三一重工', '三一', '中联重科', '徐工',
        '建筑', '施工', '工程', '房地产', '基建',
        '装修', '装饰', '建材', '水泥', '钢铁', '重工'
    ],
    '互联网': [
        '阿里巴巴', 'Alibaba', '淘宝', '天猫', '支付宝', 'Ant',
        '腾讯', 'Tencent', '微信', 'WeChat', 'QQ',
        '百度', 'Baidu', '字节跳动', 'ByteDance', '抖音', 'TikTok',
        '美团', 'Meituan', '滴滴', 'DiDi', '京东', 'JD',
        '网易', 'NetEase', '新浪', 'Sina', '搜狐', 'Sohu',
        '360', '小米', '奇虎', '互联网', '电商', '在线',
        '平台', '网络', '软件', 'SaaS', '云计算'
    ],
    '金融投资': [
        '工商银行', 'ICBC', '建设银行', 'CCB', '农业银行', 'ABC',
        '中国银行', 'BOC', '招商银行', 'CMB', '交通银行', 'BoCom',
        '平安', 'PICC', '人寿', '太保', '太平', '人保',
        '证券', '基金', '信托', '保险', '期货',
        '金融', '投资', '资产', '理财', '租赁'
    ]
}


class CompanyClassifier:
    """公司行业分类器"""

    def __init__(self):
        """初始化分类器"""
        # 编译正则表达式以提高性能
        self._patterns = {}
        for industry, keywords in INDUSTRY_KEYWORDS.items():
            # 转义特殊字符并创建正则表达式
            escaped_keywords = [re.escape(kw) for kw in keywords]
            pattern = r'({})'.format('|'.join(escaped_keywords))
            self._patterns[industry] = re.compile(pattern, re.IGNORECASE)

    def classify(self, company_name: str) -> str:
        """
        根据公司名称分类行业

        Args:
            company_name: 公司名称

        Returns:
            行业名称（如 '汽车制造', '电子制造' 等）
        """
        if not company_name:
            return '未分类'

        # 检查每个行业的关键词
        for industry, pattern in self._patterns.items():
            if pattern.search(company_name):
                return industry

        # 未匹配到任何行业
        return '未分类'

    def get_all_industries(self) -> list:
        """
        获取所有支持的行业列表

        Returns:
            行业名称列表
        """
        return list(INDUSTRY_KEYWORDS.keys())


# 全局分类器实例
_classifier = None


def get_classifier() -> CompanyClassifier:
    """获取全局分类器实例"""
    global _classifier
    if _classifier is None:
        _classifier = CompanyClassifier()
    return _classifier


def classify_company(company_name: str) -> str:
    """
    快捷分类函数

    Args:
        company_name: 公司名称

    Returns:
        行业名称
    """
    classifier = get_classifier()
    return classifier.classify(company_name)
