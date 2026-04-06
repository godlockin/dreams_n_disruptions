"""Persona Factory for generating personas with AI.

=== 约束规则文档 ===

1. 年龄 ↔ 职业约束 (_get_occupation_by_age):
   - 18-25 岁：学生、初级员工为主，排除退休/高管
   - 26-35 岁：职场早期到中期
   - 36-50 岁：职业黄金期
   - 51-65 岁：资深专家或高管
   - 65 岁以上：退休、顾问、轻体力工作，排除高强度职业（运动员、消防员、建筑工人等）

2. 教育 ↔ 职业硬约束 (_get_education_weighted):
   - 小学/初中 → 工程师、医生、律师概率为 0
   - 大学本科 → 专业职业最低要求
   - 小学/初中 → 不可能是总监、C-level
   - 高中/中专 → 极少是高管

3. 教育 ↔ 职级约束 (_get_job_level_by_occupation):
   - 体力劳动/基础服务业 → 职级上限为"主管"，极少数可达"经理"
   - 专业职业 → 职级上限为"C-level"

4. 职业 ↔ 经济状况约束 (_get_economic_status_by_occupation):
   - 公职/固定工资职业 → 排除"超高净值"
   - 体力劳动/基础服务 → 主要在中低收入及以下
   - 专业职业/高技能 → 可达成高收入/超高净值

5. 职业 ↔ 经验 ↔ 职级约束 (_get_career_dims_by_age):
   - 年龄段决定工作年限范围
   - 工作年限决定经验水平
   - 职业 + 经验决定职级上限
"""
import random
import yaml
from pathlib import Path
from typing import TYPE_CHECKING, Dict, List, Any, Optional

if TYPE_CHECKING:
    from .ai_provider.base import AIProvider
    from .persona import Persona


# Dimension pools for random generation - 增加多样性
DIMENSIONS = {
    "countries": [
        "中国", "美国", "印度", "德国", "巴西",
        "尼日利亚", "日本", "印度尼西亚", "英国", "法国",
        "墨西哥", "澳大利亚", "韩国", "意大利", "西班牙",
        "土耳其", "埃及", "南非", "加拿大", "阿根廷"
    ],
    "genders": ["男", "女"],  # 新增性别维度
    "age_groups": ["18-25 岁", "26-35 岁", "36-50 岁", "51-65 岁", "65 岁以上"],
    # 扩展职业池 - 包含更多基础服务职业和特殊职业，共 60+ 个职业
    "occupations": [
        # ==================== 技术/工程类 (6) ====================
        "软件工程师", "建筑工程师", "机械工程师", "电气工程师", "化工工程师", "环境工程师",
        # ==================== 基础体力劳动 (7) ====================
        "建筑工人", "工厂流水线工人", "农民", "清洁工", "搬运工", "矿工", "伐木工",
        # ==================== 服务业 (10) ====================
        "餐厅服务员", "酒店前台", "零售店员", "保安", "家政佣人", "理发师",
        "宾馆保洁", "停车场管理员", "电影院服务员", "游乐场工作人员",
        # ==================== 餐饮后厨 (4) ====================
        "厨师", "帮厨", "咖啡师", "调酒师",
        # ==================== 医疗/护理 (6) ====================
        "医生", "护士", "护工", "药剂师", "理疗师", "验光师",
        # ==================== 教育 (4) ====================
        "教师", "培训师", "幼教", "家教",
        # ==================== 商业/办公 (6) ====================
        "办公室文员", "销售", "会计", "人力资源", "市场营销", "客服",
        # ==================== 运输/配送 (4) ====================
        "司机", "快递员", "外卖员", "船员",
        # ==================== 公共安全/特殊职业 (8) ====================
        "警察", "消防员", "军人", "狱警", "保镖", "安检员", "边检人员", "救生员",
        # ==================== 宗教/文化 (4) ====================
        "神职人员", "僧侣", "图书管理员", "博物馆讲解员",
        # ==================== 自然/环保 (3) ====================
        "护林员", "公园管理员", "动物园饲养员",
        # ==================== 艺术/体育 (4) ====================
        "音乐家", "演员", "运动员", "健身教练",
        # ==================== 其他 (6) ====================
        "无业", "退休", "学生", "家庭主妇", "流浪汉", "囚犯"
    ],
    "economic_statuses": ["贫困线以下", "中低收入", "中产阶级", "高收入", "超高净值"],
    "political_leanings": ["保守主义", "温和保守", "中立/无党派", "温和进步", "进步主义", "自由意志主义"],
    "tech_attitudes": ["强烈排斥", "谨慎观望", "中立接受", "积极拥抱", "技术乐观主义", "技术怀疑主义"],
    # 家乡维度 - 按国家和城市层级分组（一线/二线/三四线/县城/乡镇/农村）
    "hometowns_by_country": {
        "中国": {
            "一线": ["北京", "上海", "广州", "深圳"],
            "二线": ["杭州", "武汉", "西安", "成都", "南京", "重庆", "天津"],
            "三四线": ["苏州", "无锡", "佛山", "东莞", "青岛", "大连", "厦门", "长沙", "郑州"],
            "县城": ["昆山", "义乌", "晋江", "慈溪", "余姚", "乐清", "温岭", "诸暨"],
            "乡镇": ["周庄镇", "乌镇", "西塘镇", "同里镇", "南浔镇", "角美镇"],
            "农村": ["华北农村", "江南水乡", "西南山村", "西北黄土高原", "东北平原农村"]
        },
        "美国": {
            "一线": ["纽约", "洛杉矶", "芝加哥"],
            "二线": ["旧金山", "西雅图", "波士顿", "迈阿密"],
            "三四线": ["丹佛", "波特兰", "奥斯汀", "纳什维尔", "凤凰城"],
            "县城": ["小镇", "郊区社区"],
            "乡镇": ["乡村小镇", "农场社区"],
            "农村": ["中西部农场", "南部农村", "阿巴拉契亚山区"]
        },
        "印度": {
            "一线": ["孟买", "新德里", "班加罗尔"],
            "二线": ["加尔各答", "金奈", "海德拉巴"],
            "三四线": ["浦那", "艾哈迈达巴德", "斋浦尔"],
            "县城": ["小城市", "城镇"],
            "乡镇": ["乡村", "小镇"],
            "农村": ["恒河平原农村", "南部农村"]
        },
        "德国": {
            "一线": ["柏林", "慕尼黑"],
            "二线": ["汉堡", "法兰克福", "斯图加特"],
            "三四线": ["科隆", "杜塞尔多夫", "莱比锡"],
            "县城": ["小城市", "城镇"],
            "乡镇": ["乡村小镇"],
            "农村": ["巴伐利亚农村", "黑森林地区"]
        },
        "巴西": {
            "一线": ["圣保罗", "里约热内卢"],
            "二线": ["巴西利亚", "萨尔瓦多"],
            "三四线": ["库里奇巴", "阿雷格里港"],
            "县城": ["小城市", "城镇"],
            "乡镇": ["乡村小镇"],
            "农村": ["亚马逊地区", "东北部农村"]
        },
        "尼日利亚": {
            "一线": ["拉各斯", "阿布贾"],
            "二线": ["卡诺", "伊巴丹"],
            "三四线": ["哈科特港", "贝宁城"],
            "县城": ["小城市", "城镇"],
            "乡镇": ["乡村小镇"],
            "农村": ["北部农村", "南部农村"]
        },
        "日本": {
            "一线": ["东京", "大阪"],
            "二线": ["京都", "横滨", "名古屋"],
            "三四线": ["神户", "福冈", "札幌", "广岛"],
            "县城": ["小城市", "城镇"],
            "乡镇": ["乡村小镇", "温泉町"],
            "农村": ["北海道农村", "九州农村", "四国山村"]
        },
        "印度尼西亚": {
            "一线": ["雅加达", "泗水"],
            "二线": ["万隆", "棉兰"],
            "三四线": ["三宝垄", "巨港"],
            "县城": ["小城市", "城镇"],
            "乡镇": ["乡村小镇"],
            "农村": ["爪哇农村", "巴厘岛农村"]
        },
        "英国": {
            "一线": ["伦敦"],
            "二线": ["曼彻斯特", "伯明翰"],
            "三四线": ["爱丁堡", "格拉斯哥", "利物浦"],
            "县城": ["小城市", "城镇"],
            "乡镇": ["乡村小镇"],
            "农村": ["苏格兰高地", "英格兰农村", "威尔士山村"]
        },
        "法国": {
            "一线": ["巴黎"],
            "二线": ["里昂", "马赛"],
            "三四线": ["图卢兹", "尼斯", "波尔多"],
            "县城": ["小城市", "城镇"],
            "乡镇": ["乡村小镇", "普罗旺斯小镇"],
            "农村": ["法国农村", "葡萄酒产区"]
        },
        "墨西哥": {
            "一线": ["墨西哥城", "瓜达拉哈拉"],
            "二线": ["蒙特雷", "坎昆"],
            "三四线": ["蒂华纳", "普埃布拉"],
            "县城": ["小城市", "城镇"],
            "乡镇": ["乡村小镇"],
            "农村": ["南部农村", "尤卡坦农村"]
        },
        "澳大利亚": {
            "一线": ["悉尼", "墨尔本"],
            "二线": ["布里斯班", "珀斯"],
            "三四线": ["阿德莱德", "黄金海岸"],
            "县城": ["小城市", "城镇"],
            "乡镇": ["乡村小镇", "矿区小镇"],
            "农村": ["内陆农村", "塔斯马尼亚农村"]
        },
        "韩国": {
            "一线": ["首尔"],
            "二线": ["釜山", "仁川"],
            "三四线": ["大邱", "光州"],
            "县城": ["小城市", "城镇"],
            "乡镇": ["乡村小镇"],
            "农村": ["京畿道农村", "全罗道农村"]
        },
        "意大利": {
            "一线": ["罗马", "米兰"],
            "二线": ["那不勒斯", "佛罗伦萨", "都灵"],
            "三四线": ["威尼斯", "博洛尼亚"],
            "县城": ["小城市", "城镇"],
            "乡镇": ["托斯卡纳小镇", "西西里小镇"],
            "农村": ["意大利南部农村", "撒丁岛农村"]
        },
        "西班牙": {
            "一线": ["马德里", "巴塞罗那"],
            "二线": ["瓦伦西亚", "塞维利亚"],
            "三四线": ["毕尔巴鄂", "马拉加"],
            "县城": ["小城市", "城镇"],
            "乡镇": ["安达卢西亚小镇", "加泰罗尼亚小镇"],
            "农村": ["西班牙农村", "岛屿农村"]
        },
        "土耳其": {
            "一线": ["伊斯坦布尔", "安卡拉"],
            "二线": ["伊兹密尔", "安塔利亚"],
            "三四线": ["布尔萨", "阿达纳"],
            "县城": ["小城市", "城镇"],
            "乡镇": ["乡村小镇"],
            "农村": ["安纳托利亚农村", "东部山区"]
        },
        "埃及": {
            "一线": ["开罗", "亚历山大"],
            "二线": ["吉萨", "卢克索"],
            "三四线": ["阿斯旺", "红海城市"],
            "县城": ["小城市", "城镇"],
            "乡镇": ["尼罗河小镇"],
            "农村": ["尼罗河三角洲农村", "沙漠绿洲"]
        },
        "南非": {
            "一线": ["约翰内斯堡", "开普敦"],
            "二线": ["德班", "比勒陀利亚"],
            "三四线": ["伊丽莎白港", "布隆方丹"],
            "县城": ["小城市", "城镇"],
            "乡镇": ["乡村小镇"],
            "农村": ["草原农村", "沿海农村"]
        },
        "加拿大": {
            "一线": ["多伦多", "温哥华"],
            "二线": ["蒙特利尔", "卡尔加里"],
            "三四线": ["渥太华", "埃德蒙顿"],
            "县城": ["小城市", "城镇"],
            "乡镇": ["乡村小镇", "矿业小镇"],
            "农村": ["草原农村", "北部农村"]
        },
        "阿根廷": {
            "一线": ["布宜诺斯艾利斯", "科尔多瓦"],
            "二线": ["罗萨里奥", "门多萨"],
            "三四线": ["拉普拉塔", "马德普拉塔"],
            "县城": ["小城市", "城镇"],
            "乡镇": ["乡村小镇", "牧场小镇"],
            "农村": ["潘帕斯草原", "巴塔哥尼亚"]
        },
    },
    # MBTI 维度
    "mbti_types": [
        "INTJ", "INTP", "ENTJ", "ENTP",
        "INFJ", "INFP", "ENFJ", "ENFP",
        "ISTJ", "ISFJ", "ESTJ", "ESFJ",
        "ISTP", "ISFP", "ESTP", "ESFP"
    ],
    # 教育水平维度
    "education_levels": [
        "小学及以下", "初中", "高中/中专", "职业培训", "大专", "大学本科", "硕士研究生", "博士研究生"
    ],
    # 感情状况维度（权重：单身/恋爱中/已婚概率高，离异/丧偶概率低）
    "relationship_statuses_with_weights": {
        "单身": 0.35,      # 35% 单身
        "恋爱中": 0.25,    # 25% 恋爱中
        "已婚": 0.25,      # 25% 已婚
        "离异": 0.10,      # 10% 离异
        "丧偶": 0.04,      # 4% 丧偶
        "分居": 0.01,      # 1% 分居
    },
    # 性格特征池
    "personality_traits_pool": [
        "内向", "外向", "理性", "感性", "谨慎", "冒险",
        "善良", "幽默", "严肃", "乐观", "悲观", "完美主义",
        "有责任感", "创造力强", "逻辑性强", "同理心强",
        "领导力强", "独立", "合作", "固执", "灵活", "细心"
    ],
}

# 职业 - 技能映射表（严格约束：100% 从本职业池选择，不允许跨职业）
# 每个职业 8-15 个相关技能，确保技能与职业高度匹配
OCCUPATION_SKILLS = {
    # ==================== 技术/工程类 ====================
    "软件工程师": [
        "Python", "Java", "JavaScript", "SQL", "Git",
        "系统设计", "代码审查", "单元测试", "敏捷开发",
        "Linux", "Docker", "云计算基础", "API 设计"
    ],  # 共 13 技能 - 纯 IT 技能
    "建筑工程师": [
        "CAD 制图", "结构分析", "建筑规范", "项目管理",
        "材料科学", "施工监理", "预算估算", "安全标准",
        "BIM 软件", "测量技术", "抗震设计"
    ],  # 共 11 技能 - 建筑工程技能
    "机械工程师": [
        "机械设计", "CAD 制图", "热力学", "流体力学",
        "材料力学", "制造工艺", "设备维护", "质量控制",
        "自动化", "机器人技术", "SolidWorks"
    ],  # 共 11 技能 - 机械工程技能
    "电气工程师": [
        "电路设计", "PLC 编程", "电力系统", "电机控制",
        "电子测量", "自动化控制", "电气安全", "嵌入式系统",
        "信号处理", "配电系统"
    ],  # 共 10 技能 - 电气工程技能
    "化工工程师": [
        "化工工艺", "反应工程", "分离工程", "过程控制",
        "安全工程", "环保技术", "材料腐蚀", "管道设计",
        "HAZOP 分析", "P&ID 图纸"
    ],  # 共 10 技能
    "环境工程师": [
        "环境监测", "污染控制", "环评报告", "污水处理",
        "固废处理", "大气治理", "环保法规", "清洁生产",
        "ISO14001", "碳核算"
    ],  # 共 10 技能

    # ==================== 基础体力劳动类 ====================
    "建筑工人": [
        "砌筑", "钢筋绑扎", "混凝土浇筑", "模板搭建",
        "脚手架搭设", "电动工具使用", "安全规程",
        "蓝图识图", "高空作业", "体力耐力"
    ],  # 共 10 技能 - 纯建筑施工技能，无 IT
    "工厂流水线工人": [
        "装配线作业", "质量控制", "设备操作", "产品检验",
        "包装", "物料搬运", "5S 管理", "安全规程",
        "基础设备维护", "团队协作"
    ],  # 共 10 技能 - 工厂生产技能
    "农民": [
        "作物种植", "畜牧养殖", "农机操作", "灌溉管理",
        "病虫害防治", "土壤管理", "收割技术",
        "农产品储存", "天气判断", "有机农业"
    ],  # 共 10 技能 - 农业生产技能
    "清洁工": [
        "地面清洁", "玻璃清洁", "卫生间消毒", "垃圾处理",
        "清洁剂使用", "吸尘器操作", "地毯清洗",
        "外墙清洁", "消毒杀菌", "时间管理"
    ],  # 共 10 技能 - 清洁服务技能
    "搬运工": [
        "重物搬运", "货物装卸", "叉车操作", "货物固定",
        "楼层搬运", "包装保护", "路线规划",
        "体力耐力", "团队协作", "安全操作规程"
    ],  # 共 10 技能 - 搬运技能
    "矿工": [
        "矿井开采", "爆破作业", "支护技术", "矿井通风",
        "安全监测", "矿石分选", "重型机械操作",
        "瓦斯检测", "应急救援", "体力耐力"
    ],  # 共 10 技能
    "伐木工": [
        "伐木作业", "链锯使用", "木材分级", "林木识别",
        "索道操作", "安全规程", "木材运输",
        "病虫害识别", "环保采伐", "体力耐力"
    ],  # 共 10 技能

    # ==================== 服务业类 ====================
    "餐厅服务员": [
        "点餐服务", "上菜", "餐具摆放", "客户沟通",
        "投诉处理", "收银", "餐桌礼仪", "多任务处理",
        "菜单知识", "酒水服务"
    ],  # 共 10 技能 - 餐饮服务技能
    "酒店前台": [
        "入住登记", "退房办理", "客户咨询", "电话接听",
        "预订管理", "投诉处理", "多语言服务",
        "酒店管理系统", "礼仪", "应急处理"
    ],  # 共 10 技能 - 酒店前台技能
    "零售店员": [
        "商品陈列", "客户接待", "收银", "库存管理",
        "销售技巧", "产品知识", "处理退换货",
        "促销话术", "店铺清洁", "防盗意识"
    ],  # 共 10 技能 - 零售技能
    "保安": [
        "门禁管理", "巡逻", "监控操作", "消防设备使用",
        "突发事件处理", "访客登记", "车辆引导",
        "基本格斗", "法律法规", "报告撰写"
    ],  # 共 10 技能 - 安保技能
    "家政佣人": [
        "烹饪", "洗衣熨烫", "家居清洁", "采购",
        "照顾老人", "照顾儿童", "宠物照料",
        "园艺", "家居维修", "时间管理"
    ],  # 共 10 技能 - 家政服务技能
    "理发师": [
        "剪发", "染发", "烫发", "造型设计",
        "头皮护理", "客户咨询", "工具消毒",
        "潮流趋势", "销售护发产品", "时间管理"
    ],  # 共 10 技能 - 美发技能
    "宾馆保洁": [
        "客房清洁", "床铺整理", "卫生间消毒", "补充用品",
        "布草更换", "吸尘器使用", "清洁剂使用",
        "查房", "遗失物处理", "时间管理"
    ],  # 共 10 技能
    "停车场管理员": [
        "车辆引导", "收费管理", "停车系统操作", "巡逻",
        "突发事件处理", "客户咨询", "记录填写",
        "基础交通指挥", "消防设施检查", "礼仪"
    ],  # 共 10 技能
    "电影院服务员": [
        "检票", "场次引导", "卖品销售", "影厅清洁",
        "3D 眼镜管理", "客户咨询", "投诉处理",
        "设备基础操作", "应急疏散", "礼仪"
    ],  # 共 10 技能
    "游乐场工作人员": [
        "设备操作", "安全检查", "游客引导", "票务服务",
        "应急处理", "儿童看护", "广播播报",
        "设施维护", "投诉处理", "礼仪"
    ],  # 共 10 技能

    # ==================== 餐饮后厨类 ====================
    "厨师": [
        "刀工", "烹饪技法", "菜品研发", "菜单设计",
        "食材选购", "成本控制", "厨房管理",
        "食品安全", "调味", "摆盘艺术"
    ],  # 共 10 技能 - 厨师技能
    "帮厨": [
        "食材处理", "配菜", "基础烹饪", "厨房清洁",
        "餐具清洗", "库存管理", "协助厨师",
        "食品安全", "刀具使用", "火候掌握"
    ],  # 共 10 技能 - 帮厨技能
    "咖啡师": [
        "意式浓缩", "拉花", "手冲咖啡", "咖啡豆知识",
        "咖啡机维护", "饮品制作", "客户服务",
        "吧台管理", "甜品制作", "感官品鉴"
    ],  # 共 10 技能 - 咖啡技能
    "调酒师": [
        "鸡尾酒调制", "基酒知识", "调酒技法", "酒水搭配",
        "吧台管理", "客户服务", "创意研发",
        "酒杯选择", "成本控制", "表演技巧"
    ],  # 共 10 技能

    # ==================== 医疗/护理类 ====================
    "医生": [
        "临床诊断", "病历书写", "处方开具", "医学检查解读",
        "手术治疗", "医患沟通", "急症处理",
        "专科知识", "医学研究", "持续学习"
    ],  # 共 10 技能 - 医疗技能
    "护士": [
        "静脉注射", "生命体征监测", "伤口护理", "药物管理",
        "病人照护", "医嘱执行", "护理记录",
        "急救", "感染控制", "患者教育"
    ],  # 共 10 技能 - 护理技能
    "护工": [
        "基础护理", "翻身拍背", "喂食", "陪伴",
        "康复辅助", "生命体征观察", "轮椅使用",
        "老人照护", "残疾人照护", "心理安慰"
    ],  # 共 10 技能 - 护工技能
    "药剂师": [
        "药品调配", "处方审核", "用药指导", "药物相互作用",
        "药品管理", "GSP 认证", "药物咨询",
        "不良反应监测", "库存管理", "医药法规"
    ],  # 共 10 技能
    "理疗师": [
        "物理治疗", "运动疗法", "按摩推拿", "康复评估",
        "理疗仪器", "运动指导", "疼痛管理",
        "神经康复", "骨科康复", "患者教育"
    ],  # 共 10 技能
    "验光师": [
        "视力检查", "验光操作", "配镜建议", "隐形眼镜验配",
        "眼健康检查", "仪器使用", "视功能训练",
        "青少年近视防控", "老花验配", "客户沟通"
    ],  # 共 10 技能

    # ==================== 教育类 ====================
    "教师": [
        "课程设计", "课堂管理", "学生评估", "教学方法",
        "学科知识", "作业批改", "家长沟通",
        "教育心理学", "班级活动组织", "持续学习"
    ],  # 共 10 技能 - 教学技能
    "培训师": [
        "课程开发", "演讲技巧", "成人教学法", "需求分析",
        "效果评估", "互动设计", "教材编写",
        "线上教学", "引导技巧", "反馈处理"
    ],  # 共 10 技能 - 培训技能
    "幼教": [
        "幼儿照护", "游戏设计", "儿童心理学", "手工美术",
        "音乐律动", "故事讲述", "家园沟通",
        "安全监护", "行为引导", "感统训练"
    ],  # 共 10 技能
    "家教": [
        "学科辅导", "学习方法", "学生心理", "课程设计",
        "作业辅导", "考试技巧", "家长沟通",
        "兴趣培养", "时间管理", "激励技巧"
    ],  # 共 10 技能

    # ==================== 商业/办公类 ====================
    "办公室文员": [
        "文档处理", "表格制作", "数据录入", "文件归档",
        "电话接听", "会议安排", "邮件处理",
        "办公用品管理", "接待访客", "基础财务"
    ],  # 共 10 技能 - 文员技能
    "销售": [
        "客户开发", "销售谈判", "产品演示", "合同签订",
        "客户关系维护", "市场分析", "销售报告",
        "电话销售", "渠道管理", "目标达成"
    ],  # 共 10 技能 - 销售技能
    "会计": [
        "账务处理", "报表编制", "税务申报", "成本核算",
        "财务分析", "审计配合", "发票管理",
        "财务软件", "合规审查", "预算管理"
    ],  # 共 10 技能 - 会计技能
    "人力资源": [
        "招聘面试", "员工关系", "薪酬核算", "绩效考核",
        "培训组织", "入离职办理", "社保公积金",
        "劳动合同", "员工活动", "劳动法规"
    ],  # 共 10 技能
    "市场营销": [
        "市场调研", "品牌推广", "数字营销", "内容创作",
        "社交媒体", "活动策划", "数据分析",
        "SEO/SEM", "KOL 合作", "预算管理"
    ],  # 共 10 技能
    "客服": [
        "客户咨询", "投诉处理", "售后服务", "电话礼仪",
        "工单系统", "客户回访", "情绪管理",
        "产品知识", "沟通技巧", "多任务处理"
    ],  # 共 10 技能

    # ==================== 运输/配送类 ====================
    "司机": [
        "驾驶技术", "路线规划", "车辆检查", "交通法规",
        "安全驾驶", "节油技巧", "基础维修",
        "货物固定", "时间管理", "应急处理"
    ],  # 共 10 技能 - 驾驶技能
    "快递员": [
        "包裹分拣", "路线规划", "快递配送", "签收处理",
        "客户沟通", "包裹打包", "电动车驾驶",
        "区域熟悉", "时间管理", "投诉处理"
    ],  # 共 10 技能 - 快递技能
    "外卖员": [
        "餐厅取餐", "路线规划", "准时送达", "客户沟通",
        "电动车驾驶", "APP 操作", "时间管理",
        "天气判断", "餐品保管", "投诉处理"
    ],  # 共 10 技能
    "船员": [
        "船舶驾驶", "航海技术", "船舶维护", "货物装卸",
        "安全规程", "应急响应", "航海仪器",
        "国际海事法规", "渔业技术", "体力耐力"
    ],  # 共 10 技能

    # ==================== 公共安全/特殊职业类 ====================
    "警察": [
        "刑侦技术", "治安管理", "交通执法", "刑事侦查",
        "枪械使用", "格斗技能", "法律法规",
        "审讯技巧", "证据收集", "应急处突"
    ],  # 共 10 技能
    "消防员": [
        "灭火救援", "消防设备", "抢险救灾", "应急救援",
        "火场侦查", "破拆技术", "急救技能",
        "消防法规", "体能训练", "团队协作"
    ],  # 共 10 技能
    "军人": [
        "武器操作", "战术训练", "体能训练", "军事理论",
        "野外生存", "侦察技术", "通信设备",
        "爆破技术", "格斗技能", "纪律服从"
    ],  # 共 10 技能
    "狱警": [
        "监管安全", "罪犯管理", "巡逻检查", "应急处突",
        "法律法规", "心理辅导", "警戒具使用",
        "搜身检查", "监控操作", "报告撰写"
    ],  # 共 10 技能
    "保镖": [
        "格斗技能", "风险评估", "安全规划", "驾驶技术",
        "枪械使用", "侦察意识", "应急反应",
        "礼仪", "保密意识", "体能训练"
    ],  # 共 10 技能
    "安检员": [
        "X 光机操作", "金属探测", "危险品识别", "人身检查",
        "行李检查", "法律法规", "应急处理",
        "客户沟通", "监控操作", "报告填写"
    ],  # 共 10 技能
    "边检人员": [
        "证件查验", "出入境管理", "法律法规", "人脸识别",
        "可疑人员识别", "国际惯例", "外语沟通",
        "系统操作", "应急处理", "礼仪"
    ],  # 共 10 技能
    "救生员": [
        "游泳技能", "水上救援", "心肺复苏", "急救技术",
        "风险识别", "救生设备", "安全巡查",
        "溺水处理", "体能训练", "应急反应"
    ],  # 共 10 技能

    # ==================== 宗教/文化类 ====================
    "神职人员": [
        "宗教仪式", "教义讲解", "心理辅导", "礼拜主持",
        "经文研读", "宗教咨询", "社区服务",
        "宗教法规", "礼仪规范", "慈善组织"
    ],  # 共 10 技能
    "僧侣": [
        "佛经研读", "禅修指导", "法会主持", "寺庙管理",
        "素食烹饪", "佛教礼仪", "心理辅导",
        "书法抄经", "茶道", "素食养生"
    ],  # 共 10 技能
    "图书管理员": [
        "图书分类", "信息检索", "读者服务", "图书采购",
        "数据库管理", "阅读推广", "参考咨询",
        "档案管理", "数字化管理", "活动策划"
    ],  # 共 10 技能
    "博物馆讲解员": [
        "文物知识", "讲解技巧", "历史文化", "礼仪",
        "外语翻译", "观众互动", "展览策划",
        "教育推广", "应急处理", "声音控制"
    ],  # 共 10 技能

    # ==================== 自然/环保类 ====================
    "护林员": [
        "森林巡护", "防火监测", "野生动植物识别", "病虫害防治",
        "林业法规", "地图识别", "野外生存",
        "盗伐巡查", "生态监测", "体力耐力"
    ],  # 共 10 技能
    "公园管理员": [
        "园区管理", "游客服务", "绿化养护", "设施维护",
        "安全管理", "活动策划", "投诉处理",
        "环境卫生", "植物养护", "应急处理"
    ],  # 共 10 技能
    "动物园饲养员": [
        "动物饲养", "动物行为观察", "饲料配制", "圈舍清洁",
        "动物医疗配合", "繁殖管理", "安全规程",
        "动物训练", "科普讲解", "应急处理"
    ],  # 共 10 技能

    # ==================== 艺术/体育类 ====================
    "音乐家": [
        "乐器演奏", "乐理知识", "视唱练耳", "音乐创作",
        "录音技术", "演出经验", "音乐史",
        "合奏协作", "音乐教学", "舞台表现"
    ],  # 共 10 技能
    "演员": [
        "表演技巧", "台词功底", "剧本分析", "角色塑造",
        "镜头感", "情感表达", "形体训练",
        "即兴表演", "配音", "舞台走位"
    ],  # 共 10 技能
    "运动员": [
        "专项技术", "体能训练", "比赛策略", "心理辅导",
        "营养管理", "康复训练", "团队协作",
        "规则理解", "抗压能力", "自律"
    ],  # 共 10 技能
    "健身教练": [
        "健身指导", "训练计划", "营养建议", "动作纠正",
        "体测分析", "器械使用", "销售技巧",
        "急救知识", "激励技巧", "解剖学基础"
    ],  # 共 10 技能

    # ==================== 其他 ====================
    "无业": [
        "求职技能", "基础电脑操作", "时间管理",
        "生活自理", "家务", "志愿者经验",
        "自学能力", "社交网络"
    ],  # 共 8 技能 - 生活技能
    "退休": [
        "养生保健", "家务管理", "园艺", "书法",
        "广场舞", "棋牌", "照顾孙辈",
        "社区活动", "烹饪", "旅行规划"
    ],  # 共 10 技能 - 退休生活技能
    "学生": [
        "学习方法", "考试技巧", "笔记整理", "时间管理",
        "团队合作", "演讲", "基础电脑操作",
        "外语", "兴趣特长", "社交媒体"
    ],  # 共 10 技能 - 学生技能
    "家庭主妇": [
        "烹饪", "家务管理", "育儿", "时间管理",
        "家庭财务", "采购", "家居整理",
        "家庭关系", "手工制作", "社区活动"
    ],  # 共 10 技能
    "流浪汉": [
        "生存技能", "乞讨", "捡废品", "寻找庇护所",
        "食物获取", "天气判断", "基础医疗",
        "社会救助申请", "心理承受", "适应能力"
    ],  # 共 10 技能
    "囚犯": [
        "基础劳动", "规则遵守", "时间管理", "心理调适",
        "职业技能培训", "文化教育", "法律学习",
        "冲突避免", "资源争取", "改造表现"
    ],  # 共 10 技能
}

# Name pools by country and gender - 按性别分开
NAME_POOLS = {
    "中国": {
        "男": ["张伟", "李强", "王刚", "刘洋", "陈杰", "杨帆", "黄勇", "周杰", "吴明", "郑浩"],
        "女": ["李娜", "王静", "刘敏", "陈静", "杨丽", "黄敏", "周婷", "吴娟", "郑雪", "林梅"]
    },
    "美国": {
        "男": ["John", "Michael", "David", "James", "Robert", "William", "Joseph", "Thomas"],
        "女": ["Emily", "Sarah", "Jessica", "Ashley", "Jennifer", "Elizabeth", "Amanda", "Stephanie"]
    },
    "印度": {
        "男": ["Raj", "Amit", "Vikram", "Sanjay", "Arjun", "Karan", "Rahul", "Manoj"],
        "女": ["Priya", "Sneha", "Anita", "Deepa", "Kavita", "Meera", "Pooja", "Shruti"]
    },
    "德国": {
        "男": ["Hans", "Klaus", "Stefan", "Michael", "Andreas", "Thomas", "Markus", "Christian"],
        "女": ["Emma", "Greta", "Anna", "Sophie", "Maria", "Elisabeth", "Julia", "Sandra"]
    },
    "巴西": {
        "男": ["João", "Pedro", "Carlos", "Lucas", "Marcos", "Paulo", "Rafael", "Bruno"],
        "女": ["Maria", "Ana", "Julia", "Mariana", "Fernanda", "Camila", "Patricia", "Luciana"]
    },
    "尼日利亚": {
        "男": ["Chidi", "Olu", "Emeka", "Tunde", "Ade", "Olumide", "Femi", "Bola"],
        "女": ["Amara", "Zainab", "Aisha", "Fatima", "Chioma", "Ngozi", "Adunni", "Kemi"]
    },
    "日本": {
        "男": ["太郎", "健太", "大辅", "翔太", "隆", "诚", "拓也", "康弘"],
        "女": ["花子", "美咲", "爱", "结衣", "樱", "葵", "七海", "真央"]
    },
    "印度尼西亚": {
        "男": ["Budi", "Agus", "Eko", "Wawan", "Dedi", "Rudi", "Joko", "Hari"],
        "女": ["Siti", "Dewi", "Rina", "Putri", "Sri", "Ratna", "Wulan", "Indah"]
    },
    "英国": {
        "男": ["James", "Oliver", "Harry", "Jack", "George", "William", "Henry", "Arthur"],
        "女": ["Emma", "Charlotte", "Sophie", "Olivia", "Amelia", "Isla", "Ava", "Mia"]
    },
    "法国": {
        "男": ["Pierre", "Jean", "Michel", "François", "Nicolas", "Philippe", "Laurent", "David"],
        "女": ["Marie", "Sophie", "Isabelle", "Camille", "Nathalie", "Céline", "Aurélie", "Sandrine"]
    },
    "墨西哥": {
        "男": ["Miguel", "Juan", "Carlos", "José", "Luis", "Pedro", "Antonio", "Francisco"],
        "女": ["María", "Guadalupe", "Juanita", "Martha", "Ana", "Carmen", "Rosa", "Elena"]
    },
    "澳大利亚": {
        "男": ["Jack", "Oliver", "Noah", "Liam", "William", "James", "Henry", "Charlie"],
        "女": ["Charlotte", "Olivia", "Ava", "Mia", "Isla", "Sophie", "Amelia", "Ruby"]
    },
    "韩国": {
        "男": ["민준", "서준", "도윤", "예준", "시우", "지훈", "주원", "현우"],
        "女": ["서연", "지우", "민서", "예은", "수빈", "하은", "채원", "은서"]
    },
    "意大利": {
        "男": ["Giuseppe", "Giovanni", "Marco", "Alessandro", "Luca", "Matteo", "Lorenzo", "Andrea"],
        "女": ["Sofia", "Giulia", "Aurora", "Alice", "Ginevra", "Viola", "Emma", "Chiara"]
    },
    "西班牙": {
        "男": ["Antonio", "José", "Manuel", "Francisco", "David", "José Antonio", "Daniel", "Carlos"],
        "女": ["María", "Isabel", "Ana", "María José", "Carmen", "Lucía", "María Dolores", "Paula"]
    },
    "土耳其": {
        "男": ["Mehmet", "Mustafa", "Ahmet", "Ali", "Hüseyin", "İbrahim", "İsmail", "Hasan"],
        "女": ["Ayşe", "Fatma", "Emine", "Hatice", "Zeynep", "Elif", "Meryem", "Şükriye"]
    },
    "埃及": {
        "男": ["Ahmed", "Mohamed", "Mahmoud", "Hassan", "Hussein", "Ali", "Omar", "Mostafa"],
        "女": ["Fatima", "Aisha", "Mariam", "Nour", "Hoda", "Samira", "Nadia", "Mona"]
    },
    "南非": {
        "男": ["Sipho", "Bongani", "Thabo", "Mandla", "Jabu", "Zanele", "Bhekani", "Siyabonga"],
        "女": ["Nomsa", "Thandiwe", "Nomvula", "Busisiwe", "Zanele", "Nokuthula", "Refilwe", "Amahle"]
    },
    "加拿大": {
        "男": ["Liam", "Noah", "Oliver", "Ethan", "Jack", "William", "James", "Benjamin"],
        "女": ["Olivia", "Emma", "Charlotte", "Amelia", "Sophia", "Ava", "Mia", "Isabella"]
    },
    "阿根廷": {
        "男": ["Santiago", "Matías", "Benjamín", "Nicolás", "Tomás", "Felipe", "Agustín", "Lucas"],
        "女": ["Valentina", "Martina", "Sofía", "Isabella", "Emilia", "Mía", "Agustina", "Delfina"]
    },
}


class PersonaFactory:
    """Factory for generating personas with AI enrichment."""

    # 模板库缓存
    _template_library: Optional[Dict[str, Any]] = None

    def __init__(self, ai_provider: "AIProvider"):
        self.ai_provider = ai_provider
        self._load_templates()

    def _load_templates(self) -> None:
        """Load persona templates from YAML file."""
        if PersonaFactory._template_library is not None:
            return  # Already loaded

        try:
            template_path = Path(__file__).parent.parent / "data" / "persona_templates.yaml"
            if template_path.exists():
                with open(template_path, "r", encoding="utf-8") as f:
                    PersonaFactory._template_library = yaml.safe_load(f)
                print(f"[模板库] 已加载 {len(PersonaFactory._template_library.get('countries', {}))} 个国家的模板")
            else:
                print(f"[模板库] 警告：模板文件不存在 {template_path}，将使用基础 fallback")
                PersonaFactory._template_library = {}
        except Exception as e:
            print(f"[模板库] 加载失败：{e}，将使用基础 fallback")
            PersonaFactory._template_library = {}

    def _generate_fallback_story(self, persona: "Persona") -> Dict[str, str]:
        """Generate fallback background story using template library.

        Combines country-specific, occupation-specific, and random elements
        to create a coherent, detailed background story >100 characters.

        === 改进目标 ===
        - 避免模板化表述（如"xx 长大，一次意外让 ta，现在在 xx"）
        - 生成更具体、更个性化的内容
        - 为不同国家/职业创建特色模板
        """
        import random

        templates = PersonaFactory._template_library or {}
        countries = templates.get("countries", {})
        occupations = templates.get("occupations", {})
        random_elements = templates.get("random_elements", {})

        country = persona.country
        occupation = persona.occupation
        age_group = persona.age_group
        name = persona.name
        hometown = persona.hometown
        education = persona.education
        work_experience = persona.work_experience
        economic_status = persona.economic_status

        # Get country-specific templates
        country_data = countries.get(country, {})
        country_templates = country_data.get("templates", [])

        # Select country template - prioritize diverse templates
        if country_templates:
            base_template = random.choice(country_templates)
        else:
            # Rich default templates for unknown countries - avoid the dreaded "xx 长大"
            default_templates = [
                "{year}年的{hometown}，{name}的故事从这里开始。{father_name}和{mother_name}用他们的方式养育了{name}，{father_quote}是他们常挂在嘴边的话。{education}改变了 TA 的命运轨迹，从{hometown}到{occupation}，这条路走了{work_experience}。",
                "{hometown}的{district}区是{name}的故乡。{childhood_scene}构成了 TA 对家的全部想象。{father_name}是位{father_job}，{mother_name}是{mother_occupation}，他们用辛劳换来了{name}的成长。如今{age_group}的{name}在{occupation}行业深耕，{current_detail}。",
                "在{street}长大的{name}，每天清晨都能听到{local_sound}。{sensory_detail}是记忆中最熟悉的味道。{education}毕业后，{name}选择{occupation}作为职业，这一干就是{work_experience}。{milestone_detail}的那一刻，{name}感到所有的努力都值得。",
                "{name}出生在{hometown}的一个{housing_type}家庭。{year}年出生时，{birth_context}。{father_name}常说'{father_quote}'，这句话塑造了{name}的价值观。成为{occupation}后，{occupation_detail}。",
                "{local_landmark}见证了{name}的成长。{description_opening}。{family_background}。{education}是人生的转折点，{name}选择{occupation}作为职业，{occupation_reason}。{work_experience}过去，{name}依然记得{memory_detail}。",
            ]
            base_template = random.choice(default_templates)

        # Get random elements for this country
        country_years = random_elements.get("years", {}).get(country.lower().replace(' ', '_'), [1985, 1988, 1991, 1994, 1997])
        country_seasons = random_elements.get("seasons", ["春", "夏", "秋", "冬"])
        country_streets = country_data.get("streets", ["和平里街道", "朝阳社区", "南城老巷", "海淀大街"])
        country_names = country_data.get("names", ["张伟", "李娜", "王芳", "刘洋", "陈静", "杨帆"])
        country_landmarks = country_data.get("landmarks", ["老城区钟楼", "人民公园", "古城墙遗址", "滨江长廊"])
        country_housing = random_elements.get("housing_types", {}).get(country.lower().replace(' ', '_'), ["小区楼房", "单位宿舍", "老式里弄"])
        father_jobs = random_elements.get("father_jobs", {}).get(country.lower().replace(' ', '_'), ["工厂工人", "小学教师", "个体户", "公务员"])
        mother_jobs = random_elements.get("mother_jobs", {}).get(country.lower().replace(' ', '_'), ["纺织女工", "小学教师", "护士", "售货员"])
        sensory_details = random_elements.get("sensory_details", {}).get(country.lower().replace(' ', '_'), ["早餐摊的豆浆味", "胡同里的槐花香", "菜市场的喧闹声"])
        childhood_memories = random_elements.get("childhood_memories", {}).get(country.lower().replace(' ', '_'), ["和小伙伴跳皮筋", "暑假去外婆家", "过年收压岁钱"])
        father_quotes = random_elements.get("father_quotes", {}).get(country.lower().replace(' ', '_'), ["做人要厚道", "知识改变命运", "吃得苦中苦方为人上人"])
        milestones = random_elements.get("milestones", {}).get(country.lower().replace(' ', '_'), ["第一次拿到工资给父母买了礼物", "在公司第一次独立负责项目"])

        # Local sounds for atmosphere
        local_sounds = random_elements.get("local_sounds", {}).get(country.lower().replace(' ', '_'), ["清晨的广场舞音乐", "胡同里的叫卖声", "楼下的自行车铃声"])

        # Get occupation-specific phrases
        occ_data = occupations.get(occupation, {})
        occ_phrases = occ_data.get("phrases", [])
        occ_achievements = occ_data.get("achievements", [])
        occ_details = occ_data.get("details", [])

        # Generate specific details with more variety
        year = random.choice(country_years) if country_years else random.choice([1985, 1988, 1991, 1994, 1997])
        season = random.choice(country_seasons) if country_seasons else random.choice(["春", "夏", "秋", "冬"])
        street = random.choice(country_streets) if country_streets else random.choice(["和平里街道", "朝阳社区", "南城老巷"])
        landmark = random.choice(country_landmarks) if country_landmarks else random.choice(["老城区钟楼", "人民公园"])
        housing = random.choice(country_housing) if country_housing else random.choice(["小区楼房", "单位宿舍"])
        father_name = random.choice(country_names[:3]) if len(country_names) >= 3 else (country_names[0] if country_names else "父亲")
        mother_name = random.choice(country_names[3:6]) if len(country_names) > 3 else (country_names[-1] if country_names else "母亲")
        father_job = random.choice(father_jobs) if father_jobs else random.choice(["工人", "教师", "售货员"])
        mother_job = random.choice(mother_jobs) if mother_jobs else random.choice(["教师", "护士", "家庭主妇"])
        sensory = random.choice(sensory_details) if sensory_details else random.choice(["早餐摊的豆浆味", "胡同里的槐花香"])
        childhood = random.choice(childhood_memories) if childhood_memories else random.choice(["和小伙伴跳皮筋", "暑假去外婆家"])
        father_quote = random.choice(father_quotes) if father_quotes else random.choice(["做人要厚道", "知识改变命运"])
        milestone = random.choice(milestones) if milestones else random.choice(["第一次拿到工资", "买了自己的第一套房子"])
        local_sound = random.choice(local_sounds) if local_sounds else random.choice(["清晨的叫卖声", "楼下的自行车铃声"])

        # Occupation-specific additions
        occ_phrase = random.choice(occ_phrases) if occ_phrases else ""
        occ_achievement = random.choice(occ_achievements) if occ_achievements else ""
        occ_detail = random.choice(occ_details) if occ_details else ""

        # Build the story by replacing placeholders
        replacements = {
            "{year}": str(year),
            "{season}": season,
            "{name}": name,
            "{hometown}": hometown,
            "{street}": street,
            "{district}": street,
            "{landmark}": landmark,
            "{local_landmark}": landmark,
            "{housing_type}": housing,
            "{father_name}": father_name,
            "{mother_name}": mother_name,
            "{father_job}": father_job,
            "{mother_job}": mother_job,
            "{occupation}": occupation,
            "{education}": education,
            "{work_experience}": str(work_experience),
            "{age_group}": age_group,
            "{country}": country,
            "{sensory_detail}": sensory,
            "{childhood_memory}": childhood,
            "{childhood_scene}": f"{year}年{season}天，{name}在{hometown}的{street}开始了 TA 的人生旅程",
            "{childhood_event}": childhood,
            "{father_quote}": father_quote,
            "{milestone_detail}": milestone,
            "{achievement_detail}": occ_achievement if occ_achievement else f"在{occupation}行业取得了不错的成绩，获得同事和领导的认可",
            "{occ_phrase}": occ_phrase if occ_phrase else f"{name}在{occupation}岗位上默默耕耘，用专业和责任心对待每一项任务",
            "{occ_detail}": occ_detail if occ_detail else f"每天处理与{occupation}相关的工作，积累了宝贵的实践经验",
            "{description_opening}": f"{name}的故事始于{hometown}，{year}年的那个{season}天，命运的门轻轻开启",
            "{family_background}": f"父亲{father_name}是{father_job}，母亲{mother_name}是{mother_job}，他们用勤劳的双手撑起了这个家",
            "{occupation_reason}": f"因为对{occupation}的热爱和兴趣，{name}选择了这条道路并一直坚持至今",
            "{memory_detail}": f"收到{education}录取通知书的那天，{name}站在{landmark}前，心中充满了对未来的憧憬",
            "{birth_context}": f"{hometown}正迎来新的发展机遇，整个城市充满了活力与希望",
            "{house_description}": f"一栋温馨的家，虽然不大却充满了欢声笑语",
            "{birth_detail}": f"{name}出生在{hometown}的一个{housing}家庭，是家中的{random.choice(['老大', '老二', '独子', '独女'])}",
            "{parents_description}": f"{father_name}和{mother_name}用他们朴实的方式养育着{name}，言传身教着做人的道理",
            "{reflection}": f"回首过去，{name}对选择在{occupation}行业无怨无悔，这条路虽然不易但充满意义",
            "{scene_description}": f"年少的{name}常在{landmark}附近徘徊，憧憬着未来的模样",
            "{current_detail}": f"如今{name}已是{occupation}行业的资深人士，{work_experience}年的历练让 TA 更加成熟稳重",
            "{current_status}": random.choice(["生活平静而充实", "工作家庭两不误", "在行业中稳步发展", "过着平凡而幸福的生活"]),
            "{current_life}": f"现在{name}居住在{hometown}，{random.choice(['每天朝九晚五', "周末陪家人散步", "享受着工作带来的成就感"])})",
            "{occupation_detail}": f"作为{occupation}，{name}每天都在为{random.choice(['客户提供专业服务', '社会创造价值', '实现自我价值'])}而努力",
            "{milestone}": milestone,
            "{local_sound}": local_sound,
            # Additional placeholders that may appear in templates
            "{state}": country,
            "{birth_context}": f"{year}年那个{season}天，{name}伴随着哭声来到了这个世界",
            "{house_description}": f"一栋普通的{housing}",
            "{siblings}": random.choice(["3", "2", "一个", "两个"]),
            "{family_value}": random.choice(["诚实守信", "勤劳节俭", "与人为善", "积极向上"]),
            "{current_status}": random.choice(["生活平静而充实", "工作家庭两不误", "在行业中稳步发展", "过着平凡而幸福的生活"]),
            "{birth_detail}": f"{name}出生在一个{housing}家庭，是家中的{random.choice(['老大', '老二', '独子', '独女'])}",
            "{parents_description}": f"{father_name}和{mother_name}用他们的方式养育了{name}",
            "{reflection}": f"回首过去，{name}对选择在{occupation}行业无怨无悔",
            "{description_opening}": f"{year}年的{hometown}，{name}的故事从这里开始",
            "{scene_description}": f"清晨的{landmark}，总是能看到{name}小时候玩耍的身影",
            "{childhood_description}": f"充满{random.choice(['欢笑', '温暖', '快乐', '回忆'])}的童年",
            "{childhood_element}": random.choice(["邻里互助", "家庭和睦", "朋友相伴", "师生情谊"]),
            "{father_work_detail}": f"在{father_job}岗位上一干就是几十年",
            "{current_reflection}": f"如今{name}已是{occupation}行业的资深人士",
            "{opening_scene}": f"每天清晨，{name}从{street}的家中出发开始新的一天",
            "{family_background}": f"{father_name}是{father_job}，{mother_name}是{mother_job}",
            "{current_life}": f"现在{name}居住在{hometown}，过着{random.choice(['平静', '忙碌', '充实', '简单'])}的生活",
            "{milestone_memory}": milestone,
            "{life_lesson}": random.choice(["做人要诚实", "努力才有收获", "家最重要", "健康是福"]),
            "{value}": random.choice(["诚信", "勤奋", "孝顺", "善良"]),
            "{occupation_reason}": f"因为{random.choice(['热爱', '兴趣', '家庭影响', '社会需求'])}选择了{occupation}",
            "{father_company}": f"{random.choice(['大型', '知名', '本地', '外资'])}{random.choice(['科技', '制造', '服务', '贸易'])}公司",
            "{mother_occupation}": mother_job,
            "{father_description}": f"工作认真负责，深受同事尊敬",
            "{mother_description}": f"温柔贤惠，把家里打理得井井有条",
            "{school_location}": f"{hometown}的{random.choice(['重点', '普通', '知名'])}{random.choice(['小学', '中学', '大学'])}",
            "{school_memory}": random.choice(["成绩名列前茅", "参加社团活动", "结交了一生的朋友", "遇到了影响一生的老师"]),
            "{commitment_detail}": f"决心在{occupation}领域深耕细作",
            "{reflection_on_change}": f"{landmark}的变化见证了{hometown}的发展",
            "{description_scene}": f"年少的{name}常在{landmark}附近徘徊，憧憬着未来",
            "{mother_quote}": random.choice(["好好学习", "做人要厚道", "家和万事兴", "平安是福"]),
            # Additional fallback placeholders for any remaining templates
            "{memory_detail}": f"{milestone}的那一刻",
            "{father_workplace}": f"{father_job}工作场所",
            "{mother_workplace}": f"{mother_job}工作场所",
            "{childhood_experience}": childhood,
            "{num}": random.choice(["数百", "数十", "众多", "无数"]),
            "{tech_stack}": random.choice(["Python", "Java", "React", "前端框架", "后端系统"]),
            # Missing placeholders from country templates
            "{local_feature}": random.choice(["古树", "石碑", "喷泉", "小桥", "凉亭"]),
            "{historical_context}": random.choice(["快速发展", "城市更新", "产业转型", "文化复兴"]),
            "{workplace}": f"{father_job}和{mother_job}的工作单位",
            "{description_detail}": f"{housing}里装满了童年的欢声笑语",
            "{object}": random.choice(["一本专业书", "一个工具箱", "一台旧相机", "一支钢笔"]),
            "{current_detail}": f"在{occupation}行业默默耕耘，用专业和责任心对待每一项任务",
            "{achievement_detail}": f"因工作表现优异获得{random.choice(['年度优秀员工', '行业表彰', '客户好评'])}",
            "{milestone_detail}": milestone,
            "{description_opening}": f"{year}年的{hometown}，{name}的故事从这里开始",
            "{childhood_memory}": childhood,
            "{childhood_event}": childhood,
            "{local_sound}": local_sound,
            "{local_landmark}": landmark,
            "{housing}": housing,
            "{street}": street,
            "{season}": season,
            "{year}": str(year),
            # Additional missing placeholders from international templates
            "{achievement}": f"在{occupation}岗位上是{random.choice(['业务骨干', '资深员工', '值得信赖的专家'])}，{random.choice(['获得过多项荣誉', '深受同事尊敬', '积累了丰富的经验'])}",
            # Deep story elements for richer fallback content
            "{happiest_memory}": f"{milestone}的那一刻，{father_name}和{mother_name}都为 TA 感到骄傲",
            "{saddest_memory}": f"{random.choice(['最疼爱 TA 的祖母去世', '因为工作错过了父亲的寿宴', '一次重要的项目失败'])}，让{name}陷入了自我怀疑",
            "{turning_point_memory}": f"{education}毕业那年，{name}面临多个选择，最终决定进入{occupation}行业，这个选择改变了整个人生轨迹",
            "{unfulfilled_dream}": f"一直想开一家自己的{occupation}工作室，但因为资金和经验原因迟迟未能实现",
            "{school_location}": f"{hometown}的{random.choice(['第一', '重点', '知名'])}{random.choice(['小学', '中学', '大学'])}",
            "{school_memory}": random.choice(["成绩名列前茅", "参加了辩论社", "是校队成员", "遇到了影响一生的老师"]),
            "{father_company}": f"{random.choice(['当地', '知名', '大型'])}{random.choice(['公司', '工厂', '机构'])}",
            "{mother_workplace}": f"{mother_job}工作场所",
            "{childhood_scene}": f"{year}年{season}天，{name}在{hometown}的{street}开始了 TA 的人生旅程",
            "{sensory_detail}": sensory,
            "{father_description}": f"工作认真负责，深受同事尊敬",
            "{mother_description}": f"温柔贤惠，把家里打理得井井有条",
            "{childhood_event}": childhood,
            "{reflection}": f"回首过去，{name}对选择在{occupation}行业无怨无悔，这条路虽然不易但充满意义",
            "{current_status}": random.choice(["生活平静而充实", "工作家庭两不误", "在行业中稳步发展", "过着平凡而幸福的生活"]),
        }

        story = base_template
        for key, value in replacements.items():
            story = story.replace(key, str(value))

        # Add occupation-specific content if not already included
        # First replace any remaining placeholders in occ phrases
        if occ_phrase:
            occ_phrase_clean = occ_phrase
            for key, value in replacements.items():
                occ_phrase_clean = occ_phrase_clean.replace(key, str(value))
            if occ_phrase_clean not in story:
                story += " " + occ_phrase_clean

        if occ_detail:
            occ_detail_clean = occ_detail
            for key, value in replacements.items():
                occ_detail_clean = occ_detail_clean.replace(key, str(value))
            if occ_detail_clean not in story:
                story += " " + occ_detail_clean

        if occ_achievement:
            occ_achievement_clean = occ_achievement
            for key, value in replacements.items():
                occ_achievement_clean = occ_achievement_clean.replace(key, str(value))
            if occ_achievement_clean not in story:
                story += " " + occ_achievement_clean

        # Ensure story is > 150 characters
        while len(story) < 150:
            extra_detail = f"{name}记得{childhood}，那时的{sensory}至今仍记忆犹新。"
            if extra_detail not in story:
                story += " " + extra_detail
            else:
                break

        # Generate other fields with more variety
        # Core values - add more options and avoid always using the same ones
        core_values_pool = [
            "家庭幸福 > 职业成就 > 财务自由",
            "诚实正直 > 持续学习 > 健康第一",
            "社会责任 > 创新突破 > 团队协作",
            "内心平静 > 简单生活 > 精神富足",
            "影响力 > 专业卓越 > 工作生活平衡",
            "诚信为本 > 精益求精 > 传承创新",
            "独立自主 > 追求卓越 > 回馈社会",
            "稳健务实 > 长期主义 > 合作共赢",
        ]
        # Select based on persona characteristics for more consistency
        if persona.occupation in ["教师", "护士", "僧侣", "护林员"]:
            core_values = random.choice(["社会责任 > 创新突破 > 团队协作", "内心平静 > 简单生活 > 精神富足", "诚信为本 > 精益求精 > 传承创新"])
        elif persona.occupation in ["销售", "企业家", "投资人"]:
            core_values = random.choice(["影响力 > 专业卓越 > 工作生活平衡", "独立自主 > 追求卓越 > 回馈社会", "家庭幸福 > 职业成就 > 财务自由"])
        elif persona.economic_status in ["贫困线以下", "中低收入"]:
            core_values = random.choice(["家庭幸福 > 职业成就 > 财务自由", "诚实正直 > 持续学习 > 健康第一", "稳健务实 > 长期主义 > 合作共赢"])
        else:
            core_values = random.choice(core_values_pool)

        # Hidden assumptions - make them more specific and varied
        hidden_assumptions_pool = [
            ["努力会有回报", "诚信是立身之本"],
            ["知识改变命运", "健康比财富重要"],
            ["家庭是避风港", "时间比金钱宝贵"],
            ["细节决定成败", "人际关系需要经营"],
            ["天道酬勤", "百善孝为先"],
            ["先做人后做事", "吃亏是福"],
            ["一分耕耘一分收获", "家和万事兴"],
            ["知足常乐", "与人为善"],
        ]
        hidden_assumptions = random.choice(hidden_assumptions_pool)

        # Generate childhood environment - more varied and specific
        childhood_env_templates = [
            f"在{hometown}的{street}长大，住在{housing}。{sensory}是记忆中最熟悉的味道。{childhood}，那时的玩伴至今还有联系。",
            f"童年在{hometown}度过，{street}的每一个角落都留下了{name}的足迹。{local_sound}是每天必听的背景音，{sensory}让 TA 至今难忘。",
            f"{hometown}的{street}是{name}成长的地方，{housing}里装满了童年的欢声笑语。{childhood}，那些简单的快乐成为一生珍贵的回忆。",
            f"在{street}的{housing}里，{name}度过了无忧无虑的童年。{sensory}、{local_sound}、{childhood}，这些元素构成了 TA 对家的全部记忆。",
        ]
        childhood_environment = random.choice(childhood_env_templates)

        # Generate family background - more varied
        family_bg_templates = [
            f"父亲{father_name}是{father_job}，母亲{mother_name}是{mother_job}。{father_name}常说'{father_quote}'，这句话影响了{name}一生。家庭经济状况{economic_status}。",
            f"{father_name}和{mother_name}用勤劳的双手撑起了这个家。父亲是{father_job}，母亲是{mother_job}，他们用行动教会{name}什么是责任与担当。",
            f"成长在一个{economic_status}的家庭，{father_name}以{father_job}为生，{mother_name}则是{mother_job}。虽然生活不易，但家人间的爱让这个名字充满了温暖。",
            f"{father_name}是位{father_job}，{mother_name}是{mother_job}。{father_quote}是父亲常挂嘴边的话，也是{name}一生的座右铭。",
        ]
        family_background = random.choice(family_bg_templates)

        # Generate important relationships - more varied
        friend_names = country_names[6:10] if len(country_names) > 6 else ["小明", "小红", "小刚", "小丽"]
        teacher_names = ["李老师", "张老师", "王老师", "陈老师", "刘老师"]
        relationship_templates = [
            f"最好的朋友是{random.choice(friend_names)}，从 childhood 时就相识。最敬重的是{random.choice(teacher_names)}，是 TA 鼓励{name}追求{occupation}梦想。",
            f"{random.choice(friend_names)}是{name}的挚友，两人一起长大，分享了无数快乐与泪水。{random.choice(teacher_names)}的教诲让{name}明白了坚持的意义。",
            f"童年玩伴{random.choice(friend_names)}是{name}最信任的人。在学校，{random.choice(teacher_names)}发现了{name}的潜力，鼓励 TA 勇敢追梦。",
            f"有一种友谊叫{random.choice(friend_names)}和{name}，从青涩少年到成熟大人，他们一直相伴而行。{random.choice(teacher_names)}是{name}人生路上的引路人。",
        ]
        important_relationships = random.choice(relationship_templates).replace("childhood", childhood.split()[0] if childhood else "童年")

        # Generate happiest memory - more varied and specific
        happiest_templates = [
            f"{milestone}，那一刻{name}感到所有的努力都值得，父母也为 TA 感到骄傲。",
            f"当{name}站在领奖台上，手捧{occupation}行业颁发的奖项时，{father_name}和{mother_name}在台下热泪盈眶。",
            f"收到{education}录取通知书的那天，{name}站在{landmark}前，心中充满了对未来的憧憬，{father_name}拍了拍 TA 的肩膀说'{father_quote}'。",
            f"{work_experience}年前的今天，{name}第一次穿上{occupation}的制服，那种自豪感和使命感至今仍然清晰。",
            f"当{name}用自己的第一份工资给{father_name}和{mother_name}买下礼物时，看到他们脸上的笑容，{name}知道这就是成长的 meaning。",
        ]
        happiest_memory = random.choice(happiest_templates)

        # Generate saddest memory - more varied
        saddest_templates = [
            f"初中时最好的朋友{random.choice(friend_names)}因家庭搬迁转学，当时{name}难过了很久，这是 TA 第一次体会离别的滋味。",
            f"{father_name}生病住院的那段日子，{name}守在病床前，看着曾经坚强的父亲变得虚弱，心中充满了无力感。",
            f"最疼爱{name}的{random.choice(['爷爷', '奶奶', '外公', '外婆'])}去世那天，{name}站在{landmark}前，泪水模糊了视线。",
            f"一次重要的{occupation}项目失败，让{name}陷入了自我怀疑的低谷期，很久才重新找回自信。",
            f"因为工作原因错过了{random.choice(['父亲的生日', '母亲的寿宴', '孩子的第一次走路', '最好的朋友的婚礼'])}，这成为{name}心中永远的遗憾。",
        ]
        saddest_memory = random.choice(saddest_templates)

        # Generate turning point memory - more varied
        turning_point_templates = [
            f"{education}毕业那年，{name}面临多个选择，最终决定进入{occupation}行业，这个选择改变了整个人生轨迹。",
            f"在{landmark}偶遇一位资深{occupation}，那次交谈让{name}坚定了从事{occupation}的决心。",
            f"{father_name}生病后，{name}意识到必须快速成长承担责任，这是 TA 从青涩走向成熟的转折点。",
            f"一次偶然的{occupation}体验活动，让{name}发现了自己对这份工作的热爱，从此走上{occupation}的道路。",
            f"离开{hometown}去远方求学的那天，{name}站在车站回望，心中暗暗发誓一定要出人头地。",
        ]
        turning_point_memory = random.choice(turning_point_templates)

        # Generate current life - more varied
        current_life_templates = [
            f"现在居住在{hometown}的{street}附近，每天{occ_detail if occ_detail else '朝九晚五'}。周末喜欢和家人朋友聚在一起，享受闲暇时光。",
            f"在{hometown}安家的{name}，过着{economic_status}的生活。工作之余，喜欢{random.choice(['读书', '运动', '陪伴家人', '旅行'])}，寻找内心的平静。",
            f"{work_experience}年的{occupation}生涯让{name}在{hometown}有了稳定的生活。每天忙碌而充实，{random.choice(['偶尔会想起童年', '珍惜当下的每一天', '期待未来的美好'])}。",
            f"如今的{name}已是{occupation}行业的资深人士，居住在{street}附近。工作之余，最享受的是{random.choice(['一杯清茶的宁静', '与家人共度的时光', '独自思考的时刻'])}。",
        ]
        current_life = random.choice(current_life_templates)

        # Generate unfulfilled dream - more varied
        unfulfilled_dream_pool = [
            f"一直想开一家自己的{occupation}工作室，但因为资金和经验原因迟迟未能实现。",
            f"梦想是去另一个国家体验不同的{occupation}文化，但工作和家庭责任让这个计划一推再推。",
            f"想写一本关于{occupation}行业的书，记录这些年的经验和故事，但总是找不到合适的时间开始。",
            f"希望有一天能回到{hometown}的{street}，重新看看童年生活过的地方，却发现那里早已物是人非。",
            f"内心深处一直有个{random.choice(['环游世界', '学习一门新技能', '做公益帮助更多人'])}的梦想，但现实的琐碎让它只能藏在心底。",
            f"想为{father_name}和{mother_name}做更多事情，却发现时间不等人，这是{name}最大的遗憾。",
        ]
        unfulfilled_dream = random.choice(unfulfilled_dream_pool)

        return {
            "background_story": story,
            "core_values": core_values,
            "hidden_assumptions": hidden_assumptions,
            "childhood_environment": childhood_environment,
            "family_background": family_background,
            "important_relationships": important_relationships,
            "happiest_memory": happiest_memory,
            "saddest_memory": saddest_memory,
            "turning_point_memory": turning_point_memory,
            "current_life": current_life,
            "unfulfilled_dream": unfulfilled_dream,
        }

    def _get_job_level_by_occupation(self, occupation: str, experience_level: str, education: str = None) -> str:
        """根据职业、经验水平和教育生成合理的职级（硬约束）。

        规则：
        - 体力劳动/基础服务业：职级上限为"主管"，极少数可达"经理"
        - 技术职业/专业职业：职级上限为"总监"或"C-level"
        - 管理/商业职业：职级无上限
        - 退休/学生/无业：特殊职级
        - 教育 ↔ 职级硬约束：
          - 小学/初中 → 不可能是总监、C-level
          - 高中/中专 → 极少是高管
          - 大学本科 → 专业职业最低要求，可担任高管
        """
        # 教育水平对应的职级上限
        EDUCATION_LEVEL_LIMITS = {
            "小学及以下": ["初级员工", "普通员工", "高级员工"],  # 上限：高级员工
            "初中": ["初级员工", "普通员工", "高级员工", "主管"],  # 上限：主管
            "高中/中专": ["初级员工", "普通员工", "高级员工", "主管", "经理"],  # 上限：经理（极少数）
            "职业培训": ["初级员工", "普通员工", "高级员工", "主管", "经理"],
            "大专": ["初级员工", "普通员工", "高级员工", "主管", "经理", "总监"],
            "大学本科": ["初级员工", "普通员工", "高级员工", "主管", "经理", "总监", "副总裁", "C-level"],
            "硕士研究生": ["初级员工", "普通员工", "高级员工", "主管", "经理", "总监", "副总裁", "C-level"],
            "博士研究生": ["初级员工", "普通员工", "高级员工", "主管", "经理", "总监", "副总裁", "C-level"],
        }
        # 职业职级上限映射
        occupation_level_limits = {
            # 体力劳动 - 上限：主管（极少数）
            "清洁工": ["初级员工", "普通员工", "高级员工"],
            "搬运工": ["初级员工", "普通员工", "高级员工"],
            "工厂流水线工人": ["初级员工", "普通员工", "高级员工", "主管"],
            "建筑工人": ["初级员工", "普通员工", "高级员工", "主管"],
            "农民": ["初级员工", "普通员工", "高级员工"],
            "矿工": ["初级员工", "普通员工", "高级员工", "主管"],
            "伐木工": ["初级员工", "普通员工", "高级员工", "主管"],
            "船员": ["初级员工", "普通员工", "高级员工", "主管"],

            # 基础服务业 - 上限：经理（极少数）
            "餐厅服务员": ["初级员工", "普通员工", "高级员工", "主管"],
            "酒店前台": ["初级员工", "普通员工", "高级员工", "主管"],
            "零售店员": ["初级员工", "普通员工", "高级员工", "主管"],
            "保安": ["初级员工", "普通员工", "高级员工", "主管"],
            "家政佣人": ["初级员工", "普通员工", "高级员工"],
            "宾馆保洁": ["初级员工", "普通员工", "高级员工"],
            "停车场管理员": ["初级员工", "普通员工", "高级员工", "主管"],
            "电影院服务员": ["初级员工", "普通员工", "高级员工", "主管"],
            "游乐场工作人员": ["初级员工", "普通员工", "高级员工", "主管"],
            "帮厨": ["初级员工", "普通员工", "高级员工", "主管"],
            "外卖员": ["初级员工", "普通员工", "高级员工"],
            "快递员": ["初级员工", "普通员工", "高级员工", "主管"],
            "司机": ["初级员工", "普通员工", "高级员工", "主管"],
            "咖啡师": ["初级员工", "普通员工", "高级员工", "主管"],
            "调酒师": ["初级员工", "普通员工", "高级员工", "主管", "经理"],
            "理发师": ["初级员工", "普通员工", "高级员工", "主管", "经理"],
            "健身教练": ["初级员工", "普通员工", "高级员工", "主管", "经理"],

            # 技能工种 - 上限：总监（资深专家）
            "厨师": ["普通员工", "高级员工", "主管", "经理", "总监"],
            "护士": ["普通员工", "高级员工", "主管", "经理", "总监"],
            "护工": ["普通员工", "高级员工", "主管"],
            "幼教": ["普通员工", "高级员工", "主管", "经理"],
            "家教": ["普通员工", "高级员工", "主管"],
            "图书管理员": ["普通员工", "高级员工", "主管", "经理"],
            "博物馆讲解员": ["普通员工", "高级员工", "主管"],
            "救生员": ["普通员工", "高级员工", "主管"],
            "保镖": ["普通员工", "高级员工", "主管", "经理"],
            "安检员": ["普通员工", "高级员工", "主管"],
            "边检人员": ["普通员工", "高级员工", "主管", "经理"],
            "消防员": ["普通员工", "高级员工", "主管", "经理", "总监"],
            "警察": ["普通员工", "高级员工", "主管", "经理", "总监"],
            "军人": ["普通员工", "高级员工", "主管", "经理", "总监"],
            "狱警": ["普通员工", "高级员工", "主管", "经理"],

            # 专业职业 - 上限：C-level
            "教师": ["普通员工", "高级员工", "主管", "经理", "总监"],
            "医生": ["普通员工", "高级员工", "主管", "经理", "总监", "C-level"],
            "软件工程师": ["普通员工", "高级员工", "主管", "经理", "总监", "C-level"],
            "建筑工程师": ["普通员工", "高级员工", "主管", "经理", "总监", "C-level"],
            "机械工程师": ["普通员工", "高级员工", "主管", "经理", "总监", "C-level"],
            "电气工程师": ["普通员工", "高级员工", "主管", "经理", "总监", "C-level"],
            "化工工程师": ["普通员工", "高级员工", "主管", "经理", "总监"],
            "环境工程师": ["普通员工", "高级员工", "主管", "经理", "总监"],
            "会计": ["普通员工", "高级员工", "主管", "经理", "总监", "C-level"],
            "律师": ["普通员工", "高级员工", "主管", "经理", "总监", "C-level"],
            "药剂师": ["普通员工", "高级员工", "主管", "经理"],
            "理疗师": ["普通员工", "高级员工", "主管", "经理"],
            "验光师": ["普通员工", "高级员工", "主管", "经理"],

            # 商业/管理 - 无上限
            "销售": ["普通员工", "高级员工", "主管", "经理", "总监", "副总裁", "C-level"],
            "人力资源": ["普通员工", "高级员工", "主管", "经理", "总监", "副总裁"],
            "市场营销": ["普通员工", "高级员工", "主管", "经理", "总监", "副总裁"],
            "办公室文员": ["普通员工", "高级员工", "主管", "经理"],
            "客服": ["普通员工", "高级员工", "主管", "经理"],
            "培训师": ["普通员工", "高级员工", "主管", "经理", "总监"],

            # 艺术/体育 - 特殊路径
            "演员": ["初级", "中级", "高级", "权威"],
            "音乐家": ["初级", "中级", "高级", "权威"],
            "运动员": ["初级", "中级", "高级", "权威"],
            "艺术家": ["初级", "中级", "高级", "权威"],

            # 特殊状态
            "流浪汉": ["无业"],
            "无业": ["无业"],
            "囚犯": ["无业"],
            "学生": ["学生"],
            "退休": ["退休"],
            "家庭主妇": ["家庭主妇"],
            "神职人员": ["普通员工", "高级员工", "主管", "经理"],
            "僧侣": ["普通员工", "高级员工", "主管"],
            "企业家": ["C-level", "副总裁", "总监"],
            "CEO": ["C-level"],
            "投资人": ["C-level", "副总裁", "总监"],
        }

        # 获取该职业允许的职级列表
        allowed_levels = occupation_level_limits.get(occupation)

        if allowed_levels:
            # 从允许的列表中随机选择
            candidate_levels = allowed_levels.copy()
        else:
            # 未约束的职业，使用经验水平默认逻辑
            default_levels = {
                "初级": ["初级员工"],
                "中级": ["普通员工", "高级员工"],
                "高级": ["高级员工", "主管"],
                "资深": ["主管", "经理"],
                "专家": ["经理", "总监"],
                "权威": ["总监", "副总裁", "C-level"],
            }
            candidate_levels = default_levels.get(experience_level, ["普通员工"])

        # 教育水平硬约束：过滤掉教育不允许的职级
        if education:
            edu_allowed_levels = EDUCATION_LEVEL_LIMITS.get(education, EDUCATION_LEVEL_LIMITS["大学本科"])
            # 只保留教育允许的职级
            filtered_levels = [level for level in candidate_levels if level in edu_allowed_levels]
            if filtered_levels:
                candidate_levels = filtered_levels

        return random.choice(candidate_levels)

    def _get_career_dims_by_age(self, age_group: str, occupation: str, education: str = None) -> dict:
        """根据年龄段和职业生成逻辑一致的职业发展维度。

        规则：
        - 18-25 岁：通常是学生或职场新人，工作年限短，职级低
        - 26-35 岁：职场早期到中期，有一定经验
        - 36-50 岁：职业黄金期，可能是中高层
        - 51-65 岁：资深专家或高管
        - 65 岁以上：可能是退休状态或顾问角色
        """
        # 年龄到工作年限的映射（合理范围）
        experience_map = {
            "18-25 岁": ["1 年以下", "1-3 年", "3-5 年"],
            "26-35 岁": ["1-3 年", "3-5 年", "5-10 年", "10-20 年"],
            "36-50 岁": ["5-10 年", "10-20 年", "20 年以上"],
            "51-65 岁": ["10-20 年", "20 年以上"],
            "65 岁以上": ["20 年以上", "10-20 年"],  # 可能有提前退休
        }

        # 工作年限到经验水平的映射
        level_by_exp = {
            "1 年以下": ["初级"],
            "1-3 年": ["初级", "中级"],
            "3-5 年": ["中级", "高级"],
            "5-10 年": ["高级", "资深", "专家"],
            "10-20 年": ["资深", "专家", "权威"],
            "20 年以上": ["专家", "权威"],
        }

        # 经验水平到职级的映射（考虑职业差异）
        is_white_collar = occupation in ["科技/工程师", "教育/研究人员", "医疗/社会服务者",
                                          "商业/金融从业者", "政府/军事人员", "律师"]

        level_to_titles = {
            "初级": ["初级员工"] if is_white_collar else ["普通员工"],
            "中级": ["中级员工", "高级员工"],
            "高级": ["高级员工", "主管"],
            "资深": ["主管", "经理", "高级经理"],
            "专家": ["高级经理", "总监", "专家"],
            "权威": ["总监", "副总裁", "C-level", "高级专家"],
        }

        # 生成工作年限
        work_exp_options = experience_map.get(age_group, ["3-5 年"])
        work_experience = random.choice(work_exp_options)

        # 根据工作年限生成经验水平
        level_options = level_by_exp.get(work_experience, ["中级"])
        experience_level = random.choice(level_options)

        # 根据经验水平和职业生成职级（新增：职业硬约束 + 教育硬约束）
        job_level = self._get_job_level_by_occupation(occupation, experience_level, education)

        return {
            "work_experience": work_experience,
            "experience_level": experience_level,
            "job_level": job_level,
        }

    def _weighted_choice(self, pool: list, weights: dict) -> str:
        """根据权重从池中选择项目，允许小概率异常（软约束）。

        Args:
            pool: 候选项目列表
            weights: 字典，(condition_value, candidate) -> weight

        Returns:
            选中的项目
        """
        weighted_pool = []
        for item in pool:
            weight = weights.get(item, 0.1)  # 默认小权重，允许"逆袭"
            weighted_pool.extend([item] * int(weight * 100))

        if not weighted_pool:
            return random.choice(pool)

        return random.choice(weighted_pool)

    def _get_hometown_by_country(self, country: str) -> tuple[str, str]:
        """根据国家返回对应的家乡城市层级和具体地点。

        返回：(出生地层级，具体地点) 元组
        层级包括：一线、二线、三四线、县城、乡镇、农村
        """
        country_data = DIMENSIONS["hometowns_by_country"].get(country, {})
        if not country_data:
            return ("二线", "某城市")

        # 按权重选择城市层级（大部分人来自二三线及以下）
        tier_weights = {
            "一线": 0.10,      # 10% 来自一线城市
            "二线": 0.20,      # 20% 来自二线城市
            "三四线": 0.25,    # 25% 来自三四线城市
            "县城": 0.20,      # 20% 来自县城
            "乡镇": 0.15,      # 15% 来自乡镇
            "农村": 0.10,      # 10% 来自农村
        }

        tier = self._weighted_choice(list(tier_weights.keys()), tier_weights)
        locations = country_data.get(tier, ["某城市"])
        location = random.choice(locations)

        return (tier, location)

    def _get_residence_migration(self, birth_tier: str, birth_location: str,
                                  country: str, economic_status: str) -> str:
        """根据出生地和当前经济状况生成居住地（体现迁移）。

        迁移模式：
        - 一直呆在家乡 (30%)
        - 从差到好：农村/乡镇→城市 (35%)
        - 从好到差：城市→农村/乡镇 (10%, 追求简单生活/失业等)
        - 跨城市迁移：同城其他区/其他城市 (20%)
        - 跨国迁移 (5%)
        """
        # 经济状况影响迁移能力
        if economic_status == "贫困线以下":
            migration_weights = {
                "一直呆在家乡": 0.50,
                "同城其他区": 0.20,
                "国内其他城市": 0.15,
                "从差到好": 0.10,
                "从好到差": 0.03,
                "跨国迁移": 0.02,
            }
        elif economic_status == "中低收入":
            migration_weights = {
                "一直呆在家乡": 0.35,
                "同城其他区": 0.20,
                "国内其他城市": 0.25,
                "从差到好": 0.15,
                "从好到差": 0.03,
                "跨国迁移": 0.02,
            }
        elif economic_status == "中产阶级":
            migration_weights = {
                "一直呆在家乡": 0.25,
                "同城其他区": 0.15,
                "国内其他城市": 0.35,
                "从差到好": 0.15,
                "从好到差": 0.05,
                "跨国迁移": 0.05,
            }
        else:  # 高收入/超高净值
            migration_weights = {
                "一直呆在家乡": 0.15,
                "同城其他区": 0.10,
                "国内其他城市": 0.30,
                "从差到好": 0.10,
                "从好到差": 0.10,
                "跨国迁移": 0.25,
            }

        migration_type = self._weighted_choice(list(migration_weights.keys()), migration_weights)

        country_data = DIMENSIONS["hometowns_by_country"].get(country, {})

        if migration_type == "一直呆在家乡":
            return birth_location
        elif migration_type == "同城其他区":
            return f"{birth_location}其他区"
        elif migration_type == "国内其他城市":
            # 选择同国其他城市
            all_locations = []
            for tier_locs in country_data.values():
                all_locations.extend(tier_locs)
            if all_locations:
                return random.choice(all_locations)
            return "某城市"
        elif migration_type == "从差到好":
            # 从农村/乡镇迁移到城市
            better_locations = []
            for tier in ["一线", "二线", "三四线", "县城"]:
                better_locations.extend(country_data.get(tier, []))
            if better_locations:
                return random.choice(better_locations)
            return "某城市"
        elif migration_type == "从好到差":
            # 从城市迁移到农村/乡镇（追求简单生活/失业返乡等）
            worse_locations = []
            for tier in ["乡镇", "农村"]:
                worse_locations.extend(country_data.get(tier, []))
            if worse_locations:
                return random.choice(worse_locations)
            return "某小城镇"
        elif migration_type == "跨国迁移":
            # 简短说明移民身份
            return f"移民至{random.choice(['美国', '德国', '澳大利亚', '加拿大', '新加坡'])}"

        return birth_location

    def _get_education_weighted(self, economic_status: str, age_group: str, occupation: str = None) -> str:
        """根据经济状况、年龄和（可选的）职业生成教育水平（硬约束 + 软约束）。

        规则:
        - 经济状况对教育的影响：
          - 贫困线以下：小学/初中 (50%), 高中 (30%), 大专 (15%), 本科 (5%)
          - 中低收入：初中/高中 (40%), 大专 (30%), 本科 (25%), 研究生 (5%)
          - 中产阶级：高中 (15%), 大专 (20%), 本科 (50%), 研究生 (15%)
          - 高收入：大专 (10%), 本科 (45%), 研究生 (35%), 博士 (10%)
          - 超高净值：大专 (5%), 本科 (35%), 研究生 (40%), 博士 (20%)
        - 年龄对教育的影响（65 岁以上高学历概率降低）
        - 职业对教育的硬约束（如已提供职业）：
          - 专业职业（医生、律师、工程师等）→ 最低大学本科
          - 技能工种（厨师、护士等）→ 最低职业培训/大专
          - 体力劳动/基础服务 → 无最低要求

        Returns:
            教育水平字符串
        """
        education_pool = DIMENSIONS["education_levels"]

        # 专业职业列表 - 需要高等教育
        PROFESSIONAL_OCCUPATIONS = [
            "医生", "律师", "软件工程师", "建筑工程师", "机械工程师", "电气工程师",
            "化工工程师", "环境工程师", "教师", "会计", "药剂师", "理疗师",
            "验光师", "人力资源", "市场营销", "护士", "建筑师", "科学家",
        ]

        # 技能工种 - 需要职业培训或大专
        SKILLED_OCCUPATIONS = [
            "护士", "厨师", "咖啡师", "调酒师", "理发师", "健身教练",
            "会计", "办公室文员", "客服", "幼教", "图书管理员", "博物馆讲解员",
            "警察", "消防员", "军人", "狱警", "安检员", "边检人员", "救生员",
            "司机", "快递员", "外卖员", "船员", "保镖",
        ]

        # 经济状况权重基础
        economic_weights = {
            "贫困线以下": {
                "小学及以下": 0.25, "初中": 0.25, "高中/中专": 0.30,
                "职业培训": 0.10, "大专": 0.05, "大学本科": 0.05,
                "硕士研究生": 0.00, "博士研究生": 0.00
            },
            "中低收入": {
                "初中": 0.15, "高中/中专": 0.25, "职业培训": 0.15,
                "大专": 0.15, "大学本科": 0.25, "硕士研究生": 0.05,
                "博士研究生": 0.00
            },
            "中产阶级": {
                "高中/中专": 0.10, "职业培训": 0.05, "大专": 0.10,
                "大学本科": 0.50, "硕士研究生": 0.20, "博士研究生": 0.05
            },
            "高收入": {
                "大专": 0.05, "大学本科": 0.45, "硕士研究生": 0.35, "博士研究生": 0.10
            },
            "超高净值": {
                "大专": 0.05, "大学本科": 0.35, "硕士研究生": 0.40, "博士研究生": 0.20
            },
        }

        weights = economic_weights.get(economic_status, economic_weights["中产阶级"]).copy()

        # 年龄调整：65 岁以上高学历概率降低（历史原因）
        if age_group == "65 岁以上":
            weights["博士研究生"] = weights.get("博士研究生", 0) * 0.2
            weights["硕士研究生"] = weights.get("硕士研究生", 0) * 0.5
            weights["大学本科"] = weights.get("大学本科", 0) + 0.1
            weights["高中/中专"] = weights.get("高中/中专", 0) + 0.1

        # 18-25 岁正在读书，高学历概率降低
        if age_group == "18-25 岁":
            weights["博士研究生"] = weights.get("博士研究生", 0) * 0.05
            weights["硕士研究生"] = weights.get("硕士研究生", 0) * 0.2
            weights["大学本科"] = weights.get("大学本科", 0) + 0.15
            weights["高中/中专"] = weights.get("高中/中专", 0) + 0.1

        # 职业硬约束：如果提供了职业，确保教育水平满足最低要求
        if occupation:
            if occupation in PROFESSIONAL_OCCUPATIONS:
                # 专业职业：最低学历为大学本科
                weights["小学及以下"] = 0.0
                weights["初中"] = 0.0
                weights["高中/中专"] = 0.0
                weights["职业培训"] = 0.0
                weights["大专"] = 0.0
                # 重新归一化
                total = sum(weights.values())
                if total > 0:
                    weights = {k: v / total for k, v in weights.items()}
            elif occupation in SKILLED_OCCUPATIONS:
                # 技能工种：最低学历为职业培训/大专（高中也可接受）
                weights["小学及以下"] = 0.0
                weights["初中"] = 0.0
                # 重新归一化
                total = sum(weights.values())
                if total > 0:
                    weights = {k: v / total for k, v in weights.items()}

        return self._weighted_choice(education_pool, weights)

    def _get_economic_status_by_occupation(self, occupation: str) -> str:
        """根据职业生成经济状况（硬约束 + 软权重）。

        规则:
        - 某些职业有明确的经济状况上限（如警察、教师不能是超高净值）
        - 某些职业有明确的经济状况下限（如 CEO、企业家不能是贫困线以下）
        - 其他职业在合理范围内权重选择

        Returns:
            经济状况字符串
        """
        # 硬约束：某些职业不可能的经济状况
        occupation_economic_constraints = {
            # 公职/固定工资职业 - 排除"超高净值"，限制"高收入"
            "警察": ["贫困线以下", "中低收入", "中产阶级"],
            "消防员": ["贫困线以下", "中低收入", "中产阶级"],
            "军人": ["贫困线以下", "中低收入", "中产阶级"],
            "狱警": ["贫困线以下", "中低收入", "中产阶级"],
            "教师": ["贫困线以下", "中低收入", "中产阶级", "高收入"],
            "护士": ["贫困线以下", "中低收入", "中产阶级", "高收入"],
            "图书管理员": ["贫困线以下", "中低收入", "中产阶级"],
            "博物馆讲解员": ["贫困线以下", "中低收入", "中产阶级"],
            "神职人员": ["贫困线以下", "中低收入", "中产阶级"],
            "僧侣": ["贫困线以下", "中低收入"],
            "边检人员": ["中低收入", "中产阶级"],
            "安检员": ["贫困线以下", "中低收入", "中产阶级"],
            "救生员": ["贫困线以下", "中低收入", "中产阶级"],
            "保镖": ["中低收入", "中产阶级", "高收入"],

            # 体力劳动/基础服务 - 主要在中低收入及以下
            "清洁工": ["贫困线以下", "中低收入"],
            "搬运工": ["贫困线以下", "中低收入"],
            "工厂流水线工人": ["贫困线以下", "中低收入", "中产阶级"],
            "餐厅服务员": ["贫困线以下", "中低收入", "中产阶级"],
            "酒店前台": ["贫困线以下", "中低收入", "中产阶级"],
            "零售店员": ["贫困线以下", "中低收入", "中产阶级"],
            "保安": ["贫困线以下", "中低收入", "中产阶级"],
            "家政佣人": ["贫困线以下", "中低收入"],
            "宾馆保洁": ["贫困线以下", "中低收入"],
            "停车场管理员": ["贫困线以下", "中低收入", "中产阶级"],
            "电影院服务员": ["贫困线以下", "中低收入", "中产阶级"],
            "游乐场工作人员": ["贫困线以下", "中低收入", "中产阶级"],
            "帮厨": ["贫困线以下", "中低收入", "中产阶级"],
            "外卖员": ["贫困线以下", "中低收入", "中产阶级"],
            "船员": ["贫困线以下", "中低收入", "中产阶级"],
            "矿工": ["贫困线以下", "中低收入", "中产阶级"],
            "伐木工": ["贫困线以下", "中低收入", "中产阶级"],
            "农民": ["贫困线以下", "中低收入", "中产阶级"],
            "建筑工人": ["贫困线以下", "中低收入", "中产阶级"],
            "流浪汉": ["贫困线以下"],
            "无业": ["贫困线以下", "中低收入"],

            # 技能工种/技术职业 - 中产为主，部分可达高收入
            "厨师": ["中低收入", "中产阶级", "高收入"],
            "咖啡师": ["中低收入", "中产阶级"],
            "调酒师": ["中低收入", "中产阶级", "高收入"],
            "理发师": ["中低收入", "中产阶级", "高收入"],
            "司机": ["中低收入", "中产阶级"],
            "快递员": ["中低收入", "中产阶级"],
            "会计": ["中产阶级", "高收入"],
            "办公室文员": ["中低收入", "中产阶级"],
            "销售": ["中产阶级", "高收入", "超高净值"],
            "人力资源": ["中产阶级", "高收入"],
            "市场营销": ["中产阶级", "高收入"],
            "客服": ["中低收入", "中产阶级"],
            "培训师": ["中产阶级", "高收入"],
            "酒店前台": ["中低收入", "中产阶级"],
            "健身教练": ["中产阶级", "高收入"],
            "验光师": ["中产阶级", "高收入"],
            "理疗师": ["中产阶级", "高收入"],
            "药剂师": ["中产阶级", "高收入"],
            "护工": ["贫困线以下", "中低收入", "中产阶级"],
            "幼教": ["中低收入", "中产阶级"],
            "家教": ["中产阶级", "高收入"],

            # 专业职业/高技能 - 可达成高收入/超高净值
            "医生": ["中产阶级", "高收入", "超高净值"],
            "软件工程师": ["中产阶级", "高收入", "超高净值"],
            "建筑工程师": ["中产阶级", "高收入", "超高净值"],
            "机械工程师": ["中产阶级", "高收入", "超高净值"],
            "电气工程师": ["中产阶级", "高收入", "超高净值"],
            "化工工程师": ["中产阶级", "高收入", "超高净值"],
            "环境工程师": ["中产阶级", "高收入"],
            "律师": ["中产阶级", "高收入", "超高净值"],
            "演员": ["贫困线以下", "中低收入", "中产阶级", "高收入", "超高净值"],
            "音乐家": ["贫困线以下", "中低收入", "中产阶级", "高收入", "超高净值"],
            "运动员": ["中产阶级", "高收入", "超高净值"],
            "艺术家": ["贫困线以下", "中低收入", "中产阶级", "高收入", "超高净值"],

            # 商业/企业家 - 可达成超高净值
            "企业家": ["中产阶级", "高收入", "超高净值"],
            "CEO": ["高收入", "超高净值"],
            "投资人": ["高收入", "超高净值"],

            # 退休/学生 - 根据前职业/家庭决定
            "退休": ["中低收入", "中产阶级", "高收入", "超高净值"],
            "学生": ["贫困线以下", "中低收入", "中产阶级", "高收入", "超高净值"],
            "家庭主妇": ["中低收入", "中产阶级", "高收入", "超高净值"],
            "囚犯": ["贫困线以下", "中低收入"],
        }

        # 获取该职业的允许经济状况列表
        allowed_statuses = occupation_economic_constraints.get(occupation)

        if allowed_statuses:
            # 从允许的列表中随机选择
            return random.choice(allowed_statuses)
        else:
            # 未约束的职业，使用完全随机
            return random.choice(DIMENSIONS["economic_statuses"])

    def _get_occupation_weighted(self, education: str) -> str:
        """根据教育水平生成职业（软约束）。

        规则:
        - 教育水平对职业的影响：
          - 小学及以下/初中：体力劳动 (60%), 基础服务 (30%), 其他 (10%)
          - 高中/中专：基础服务 (35%), 体力劳动 (25%), 技能工种 (20%), 其他 (20%)
          - 职业培训/大专：技能工种 (30%), 基础服务 (25%), 办公文员 (20%), 其他 (25%)
          - 大学本科：专业职业 (40%), 办公/商业 (25%), 服务业 (15%), 其他 (20%)
          - 硕士研究生：专业职业 (50%), 办公/商业 (25%), 其他 (25%)
          - 博士研究生：专业职业 (70%), 其他 (30%)

        注意：经济状况对职业的约束已移至 `_get_economic_status_by_occupation()`，
        采用职业 → 经济状况的反向约束逻辑。
        """
        occupation_pool = DIMENSIONS["occupations"]

        # 教育水平权重基础 - 使用新的 60+ 职业
        education_weights = {
            "小学及以下": {
                "清洁工": 0.15, "搬运工": 0.12, "农民": 0.12, "工厂流水线工人": 0.08,
                "建筑工人": 0.08, "家政佣人": 0.08, "餐厅服务员": 0.05, "保安": 0.05,
                "保洁": 0.05, "帮厨": 0.05, "无业": 0.05, "退休": 0.05,
                "流浪汉": 0.02, "囚犯": 0.02, "矿工": 0.03, "伐木工": 0.02
            },
            "初中": {
                "清洁工": 0.10, "搬运工": 0.10, "农民": 0.10, "工厂流水线工人": 0.10,
                "建筑工人": 0.08, "家政佣人": 0.06, "餐厅服务员": 0.06, "保安": 0.05,
                "司机": 0.05, "快递员": 0.05, "退休": 0.05, "无业": 0.02,
                "宾馆保洁": 0.05, "停车场管理员": 0.03, "电影院服务员": 0.03,
                "游乐场工作人员": 0.03, "帮厨": 0.04, "矿工": 0.03, "伐木工": 0.02
            },
            "高中/中专": {
                "餐厅服务员": 0.10, "零售店员": 0.10, "酒店前台": 0.06, "保安": 0.06,
                "工厂流水线工人": 0.06, "建筑工人": 0.05, "司机": 0.06, "快递员": 0.05,
                "厨师": 0.04, "帮厨": 0.04, "咖啡师": 0.03, "理发师": 0.03,
                "办公室文员": 0.05, "销售": 0.05, "客服": 0.04, "无业": 0.02, "退休": 0.02,
                "宾馆保洁": 0.03, "停车场管理员": 0.02, "电影院服务员": 0.02,
                "游乐场工作人员": 0.02, "外卖员": 0.03, "船员": 0.02,
                "安检员": 0.02, "边检人员": 0.01, "图书管理员": 0.02, "幼教": 0.02
            },
            "职业培训": {
                "护士": 0.08, "护工": 0.08, "厨师": 0.06, "理发师": 0.05,
                "咖啡师": 0.04, "办公室文员": 0.06, "会计": 0.04, "销售": 0.06,
                "司机": 0.04, "快递员": 0.04, "培训师": 0.03, "机械工程师": 0.04,
                "电气工程师": 0.04, "建筑工程师": 0.04, "无业": 0.02, "退休": 0.04,
                "酒店前台": 0.04, "客服": 0.04, "人力资源": 0.03, "市场营销": 0.03,
                "验光师": 0.03, "理疗师": 0.03, "药剂师": 0.03, "图书管理员": 0.02,
                "健身教练": 0.03, "保安": 0.03, "安检员": 0.02, "边检人员": 0.01
            },
            "大专": {
                "办公室文员": 0.10, "会计": 0.08, "销售": 0.08, "护士": 0.06,
                "教师": 0.04, "培训师": 0.04, "软件工程师": 0.04, "机械工程师": 0.04,
                "电气工程师": 0.04, "建筑工程师": 0.04, "司机": 0.02, "快递员": 0.02,
                "餐厅服务员": 0.02, "酒店前台": 0.03, "无业": 0.02, "退休": 0.06,
                "人力资源": 0.04, "市场营销": 0.04, "客服": 0.03, "幼教": 0.03,
                "药剂师": 0.03, "理疗师": 0.03, "验光师": 0.02, "健身教练": 0.03,
                "图书管理员": 0.02, "博物馆讲解员": 0.02, "警察": 0.02, "消防员": 0.02,
                "军人": 0.02, "狱警": 0.01, "安检员": 0.02, "边检人员": 0.01
            },
            "大学本科": {
                "软件工程师": 0.12, "会计": 0.08, "销售": 0.08, "办公室文员": 0.06,
                "教师": 0.06, "护士": 0.04, "医生": 0.03, "建筑工程师": 0.04,
                "机械工程师": 0.04, "电气工程师": 0.04, "培训师": 0.04, "司机": 0.01,
                "快递员": 0.01, "餐厅服务员": 0.01, "无业": 0.02, "退休": 0.06,
                "人力资源": 0.04, "市场营销": 0.04, "客服": 0.02, "幼教": 0.03,
                "药剂师": 0.03, "理疗师": 0.03, "验光师": 0.02, "健身教练": 0.02,
                "图书管理员": 0.03, "博物馆讲解员": 0.02, "警察": 0.03, "消防员": 0.02,
                "军人": 0.02, "狱警": 0.01, "安检员": 0.01, "边检人员": 0.01,
                "化工工程师": 0.03, "环境工程师": 0.02, "保镖": 0.01, "救生员": 0.01,
                "音乐家": 0.02, "演员": 0.02, "运动员": 0.02, "艺术家": 0.01
            },
            "硕士研究生": {
                "软件工程师": 0.12, "医生": 0.10, "教师": 0.08, "会计": 0.06,
                "建筑工程师": 0.06, "机械工程师": 0.06, "电气工程师": 0.06,
                "培训师": 0.06, "办公室文员": 0.04, "销售": 0.04,
                "无业": 0.01, "退休": 0.10,
                "人力资源": 0.04, "市场营销": 0.04, "化工工程师": 0.04, "环境工程师": 0.03,
                "药剂师": 0.04, "理疗师": 0.03, "验光师": 0.02, "图书管理员": 0.03,
                "博物馆讲解员": 0.02, "警察": 0.02, "军人": 0.02, "神职人员": 0.02,
                "音乐家": 0.02, "演员": 0.02, "运动员": 0.01, "健身教练": 0.02
            },
            "博士研究生": {
                "医生": 0.25, "教师": 0.18, "软件工程师": 0.12,
                "建筑工程师": 0.06, "机械工程师": 0.06, "电气工程师": 0.06,
                "培训师": 0.04, "退休": 0.06,
                "化工工程师": 0.04, "环境工程师": 0.03, "药剂师": 0.03,
                "理疗师": 0.02, "验光师": 0.02, "图书管理员": 0.02,
                "神职人员": 0.02, "音乐家": 0.02, "演员": 0.01, "运动员": 0.01
            },
        }

        weights = education_weights.get(education, education_weights["大学本科"]).copy()

        # 注意：经济状况对职业的影响已移除，因为现在采用
        # 职业 → 经济状况的反向约束逻辑（见 _get_economic_status_by_occupation）

        return self._weighted_choice(occupation_pool, weights)

    def _get_occupation_by_age(self, age_group: str, education: str) -> str:
        """根据年龄段生成职业（硬约束）。

        规则:
        - 18-25 岁：学生、初级员工为主，排除退休/高管/高体力职业
        - 26-35 岁：职场早期到中期，无特殊限制
        - 36-50 岁：职业黄金期，无特殊限制
        - 51-65 岁：资深专家或高管，排除高体力职业
        - 65 岁以上：退休、顾问、轻体力工作，排除高强度职业

        Args:
            age_group: 年龄段
            education: 教育水平（用于约束职业选择）

        Returns:
            职业字符串
        """
        # 高体力/高强度职业列表 - 不适合老年人
        HIGH_PHYSICAL_DEMAND_OCCUPATIONS = [
            "运动员", "消防员", "建筑工人", "矿工", "伐木工", "搬运工",
            "警察", "军人", "救生员", "工厂流水线工人", "农民",
            "船员", "外卖员", "快递员",
        ]

        # 需要年轻体能的职业 - 仅适合 18-50 岁
        YOUTH_ONLY_OCCUPATIONS = [
            "运动员", "救生员",
        ]

        # 65 岁以上适合的职业（轻体力/脑力/退休状态）
        SENIOR_FRIENDLY_OCCUPATIONS = [
            "退休", "顾问", "教师", "培训师", "图书管理员", "博物馆讲解员",
            "神职人员", "僧侣", "办公室文员", "客服", "前台", "艺术家",
            "音乐家", "作家", "咨询", "幼教", "家教", "护工", "理疗师",
            "验光师", "药剂师", "会计", "人力资源", "市场营销",
        ]

        # 18-25 岁适合的职业
        YOUNG_ADULT_OCCUPATIONS = [
            "学生", "餐厅服务员", "零售店员", "酒店前台", "电影院服务员",
            "游乐场工作人员", "咖啡师", "调酒师", "帮厨", "办公室文员",
            "客服", "销售", "健身教练", "演员", "音乐家", "艺术家",
            "软件工程师", "建筑工程师", "机械工程师", "电气工程师",
            "护士", "教师", "幼教", "会计", "人力资源", "市场营销",
        ]

        if age_group == "65 岁以上":
            # 65 岁以上：排除高体力职业，优先退休/轻体力工作
            occupation = self._get_occupation_weighted(education)
            # 如果是高体力职业，重新选择
            attempts = 0
            while occupation in HIGH_PHYSICAL_DEMAND_OCCUPATIONS and attempts < 5:
                occupation = self._get_occupation_weighted(education)
                attempts += 1
            # 如果仍然是高体力职业，强制选择退休
            if occupation in HIGH_PHYSICAL_DEMAND_OCCUPATIONS:
                return "退休"
            return occupation

        elif age_group == "18-25 岁":
            # 18-25 岁：主要是学生或初级职位，排除退休/高管
            occupation = self._get_occupation_weighted(education)
            # 排除不合理的职业
            exclude = ["退休", "家庭主妇", "无业", "流浪汉", "囚犯"]
            attempts = 0
            while occupation in exclude and attempts < 5:
                occupation = self._get_occupation_weighted(education)
                attempts += 1
            # 如果仍然不合理，强制选择学生
            if occupation in exclude:
                return "学生"
            return occupation

        elif age_group == "51-65 岁":
            # 51-65 岁：排除高体力职业
            occupation = self._get_occupation_weighted(education)
            attempts = 0
            while occupation in HIGH_PHYSICAL_DEMAND_OCCUPATIONS and attempts < 5:
                occupation = self._get_occupation_weighted(education)
                attempts += 1
            return occupation

        else:
            # 26-50 岁：无特殊限制，但排除明显不合理的
            occupation = self._get_occupation_weighted(education)
            # 26-50 岁不太可能是学生（除非继续教育）
            if occupation == "学生" and random.random() < 0.9:  # 90% 概率重新选择
                return self._get_occupation_weighted(education)
            return occupation

    def _get_skills_by_occupation(self, occupation: str, num_skills: int = None) -> list:
        """根据职业生成相关技能（100% 严格约束：只从本职业池选择）。

        Args:
            occupation: 职业名称
            num_skills: 技能数量，默认 5-8 个

        Returns:
            技能列表
        """
        if num_skills is None:
            num_skills = random.randint(5, 8)

        # 获取职业对应的技能池
        skill_pool = OCCUPATION_SKILLS.get(occupation, [])

        # 如果没有对应职业池，返回空列表（避免随机选择不相关技能）
        if not skill_pool:
            return []

        # 100% 从职业池选，不允许跨职业
        return random.sample(skill_pool, min(num_skills, len(skill_pool)))

    def _validate_persona_constraints(self, age_group: str, education: str, occupation: str,
                                       job_level: str, economic_status: str) -> dict:
        """验证 persona 属性是否满足所有约束条件。

        验证规则：
        1. 年龄 ↔ 职业：65 岁以上排除高体力职业，18-25 岁排除退休
        2. 教育 ↔ 职业：专业职业最低要求本科
        3. 教育 ↔ 职级：小学/初中不可能是总监、C-level
        4. 职业 ↔ 经济状况：警察不能是超高净值，流浪汉不能是高收入

        Returns:
            dict: {"valid": bool, "errors": list[str]}
        """
        errors = []

        # 高体力/高强度职业列表
        HIGH_PHYSICAL_DEMAND_OCCUPATIONS = [
            "运动员", "消防员", "建筑工人", "矿工", "伐木工", "搬运工",
            "警察", "军人", "救生员", "工厂流水线工人", "农民",
            "船员", "外卖员", "快递员",
        ]

        # 专业职业列表
        PROFESSIONAL_OCCUPATIONS = [
            "医生", "律师", "软件工程师", "建筑工程师", "机械工程师", "电气工程师",
            "化工工程师", "环境工程师", "教师", "会计", "药剂师", "理疗师",
            "验光师", "护士",
        ]

        # 1. 年龄 ↔ 职业约束
        if age_group == "65 岁以上" and occupation in HIGH_PHYSICAL_DEMAND_OCCUPATIONS:
            errors.append(f"65 岁以上不应从事高体力职业：{occupation}")

        if age_group == "18-25 岁" and occupation in ["退休", "流浪汉", "囚犯"]:
            errors.append(f"18-25 岁不应是：{occupation}")

        # 2. 教育 ↔ 职业约束
        if education in ["小学及以下", "初中"] and occupation in PROFESSIONAL_OCCUPATIONS:
            errors.append(f"{education}学历不应从事专业职业：{occupation}")

        # 3. 教育 ↔ 职级约束
        HIGH_LEVEL_JOBS = ["总监", "副总裁", "C-level"]
        if education in ["小学及以下", "初中"] and job_level in HIGH_LEVEL_JOBS:
            errors.append(f"{education}学历不应是 {job_level}")

        if education == "高中/中专" and job_level in ["C-level"]:
            errors.append(f"{education}学历不应是 {job_level}")

        # 4. 职业 ↔ 经济状况约束
        POOR_OCCUPATIONS = ["流浪汉", "无业", "囚犯"]
        if occupation in POOR_OCCUPATIONS and economic_status in ["高收入", "超高净值"]:
            errors.append(f"{occupation}不应是 {economic_status}")

        RICH_ONLY_OCCUPATIONS = ["企业家", "CEO", "投资人"]
        if occupation in RICH_ONLY_OCCUPATIONS and economic_status == "贫困线以下":
            errors.append(f"{occupation}不应是 {economic_status}")

        PUBLIC_SERVANT_OCCUPATIONS = ["警察", "消防员", "军人", "狱警", "教师"]
        if occupation in PUBLIC_SERVANT_OCCUPATIONS and economic_status == "超高净值":
            errors.append(f"{occupation}不应是 {economic_status}")

        return {"valid": len(errors) == 0, "errors": errors}

    def generate_with_logic(self, persona_id: int) -> "Persona":
        """Generate a persona with logical attribute dependencies.

        生成顺序（修订版 - 确保所有约束生效）：
        1. country → 2. gender → 3. age_group →
        4. birth_hometown (from country) →
        5. education (weighted by age + economic_status) →
        6. occupation (constrained by age + education) →
        7. economic_status (CONSTRAINED by occupation) →
        8. skills (from occupation) →
        9. career_dims (from age + occupation + education) →
        10. residence (migration from birth_hometown + economic_status) →
        11. other_dims

        关键约束：
        - 年龄 ↔ 职业：65 岁以上排除高体力职业，18-25 岁排除退休
        - 教育 ↔ 职业：专业职业最低要求本科
        - 教育 ↔ 职级：小学/初中不可能是总监、C-level
        - 职业 ↔ 经济状况：警察不能是超高净值，流浪汉不能是高收入

        后验证步骤：检测并重新生成不合理组合
        """
        from src.persona import Persona

        # Step 1-3: 基础人口统计（独立随机）
        country = random.choice(DIMENSIONS["countries"])
        gender = random.choice(DIMENSIONS["genders"])
        age_group = random.choice(DIMENSIONS["age_groups"])

        # Step 4: 出生地家乡（基于国家）
        birth_tier, birth_location = self._get_hometown_by_country(country)

        # Step 5: 教育水平（基于年龄 + 经济状况的初步估计）
        # 注意：此时经济状况尚未确定，使用"中产阶级"作为默认权重参考
        education = self._get_education_weighted("中产阶级", age_group)

        # Step 6: 职业（基于年龄 + 教育 - 新增年龄约束）
        occupation = self._get_occupation_by_age(age_group, education)

        # Step 7: 经济状况（基于职业的硬约束 - 关键修复点）
        # 这是确保逻辑一致性的核心：警察不能是超高净值，流浪汉不能是高收入
        economic_status = self._get_economic_status_by_occupation(occupation)

        # Step 8: 专业技能（基于职业）
        skills = self._get_skills_by_occupation(occupation)

        # Step 9: 职业发展维度（基于年龄 + 职业 + 教育 - 新增教育约束）
        career_dims = self._get_career_dims_by_age(age_group, occupation, education)

        # Step 10: 居住地（基于出生地 + 经济状况的迁移逻辑）
        current_residence = self._get_residence_migration(birth_tier, birth_location, country, economic_status)

        # Step 11: 其他维度（独立随机）
        political_leaning = random.choice(DIMENSIONS["political_leanings"])
        tech_attitude = random.choice(DIMENSIONS["tech_attitudes"])

        # 性格特征：从池中选 2-4 个
        num_traits = random.randint(2, 4)
        traits = random.sample(DIMENSIONS["personality_traits_pool"], num_traits)

        # 感情状况：使用权重选择
        relationship_status = self._weighted_choice(
            list(DIMENSIONS["relationship_statuses_with_weights"].keys()),
            DIMENSIONS["relationship_statuses_with_weights"]
        )

        # Step 12: 后验证步骤 - 检测并重新生成不合理组合
        validation_result = self._validate_persona_constraints(
            age_group, education, occupation, job_level=career_dims["job_level"],
            economic_status=economic_status
        )
        if not validation_result["valid"]:
            # 如果验证失败，尝试重新生成（最多 3 次）
            for _ in range(3):
                occupation = self._get_occupation_by_age(age_group, education)
                economic_status = self._get_economic_status_by_occupation(occupation)
                career_dims = self._get_career_dims_by_age(age_group, occupation, education)
                validation_result = self._validate_persona_constraints(
                    age_group, education, occupation, job_level=career_dims["job_level"],
                    economic_status=economic_status
                )
                if validation_result["valid"]:
                    break

        return Persona(
            id=persona_id,
            name=self._generate_name(country, gender),
            country=country,
            gender=gender,
            age_group=age_group,
            occupation=occupation,
            economic_status=economic_status,
            political_leaning=political_leaning,
            tech_attitude=tech_attitude,
            # 职业发展维度（逻辑一致）
            work_experience=career_dims["work_experience"],
            experience_level=career_dims["experience_level"],
            job_level=career_dims["job_level"],
            professional_skills=", ".join(skills),
            # 地理与迁移（hometown 存储当前居住地）
            hometown=current_residence,
            mbti=random.choice(DIMENSIONS["mbti_types"]),
            education=education,
            relationship_status=relationship_status,
            personality_traits=", ".join(traits),
        )

    def generate_random(self, persona_id: int) -> "Persona":
        """Generate a base persona with logical attribute dependencies.

        Note: This method now uses generate_with_logic() for better attribute consistency.
        The old fully-random implementation is deprecated.
        """
        return self.generate_with_logic(persona_id)

    def _generate_name(self, country: str, gender: str) -> str:
        """Generate a name based on country and gender."""
        country_names = NAME_POOLS.get(country, {})

        if isinstance(country_names, dict):
            # Try gender first, then opposite gender as fallback
            names = country_names.get(gender)
            if not names:
                opposite_gender = "女" if gender == "男" else "男"
                names = country_names.get(opposite_gender)
            if not names:
                # Last resort: use any name from the pool
                all_names = []
                for names_list in country_names.values():
                    if isinstance(names_list, list):
                        all_names.extend(names_list)
                names = all_names if all_names else None

        elif isinstance(country_names, list):
            # Fallback for old format (flat list)
            names = country_names
        else:
            names = None

        # Final fallback: generate descriptive name
        if not names:
            return f"{country}{'男' if gender == '男' else '女'}"

        return random.choice(names)

    async def enrich_persona(self, persona: "Persona") -> "Persona":
        """Enrich persona with AI-generated deep background, values, and assumptions.

        深度背景故事要求（400-600 字）：
        - 由小说家、历史学家、调查记者一同书写
        - 避免模板化表述（如"xx 长大，一次意外让 ta，现在在 xx"）
        - 必须包含具体的地名、人名、事件细节
        - 体现该国文化特色和历史背景
        """
        import json
        import re

        # Template patterns that indicate low-quality fallback content
        TEMPLATE_PATTERNS = [
            r'普通社区',
            r'邻里关系和睦',
            r'父母是普通职工',
            r'氛围温馨',
            r'录取通知书',
            r'环游世界.*迟迟未能实现',
            r'街头巷尾见证了',
            r'xx 长大',
            r'一次意外让 ta',
            r'凭借努力成为',
            r'经历过高峰低谷',
            r'坚持比天赋更重要',
            r'普通家庭',
            r'平凡的家庭',
        ]

        def is_template_content(text: str) -> bool:
            """Check if content matches template patterns."""
            if not text:
                return True
            for pattern in TEMPLATE_PATTERNS:
                if re.search(pattern, text, re.IGNORECASE):
                    return True
            return False

        def validate_persona_data(data: dict) -> bool:
            """Validate that AI-generated content is not template-like."""
            # Check key fields for template content
            fields_to_check = [
                "background_story",
                "childhood_environment",
                "family_background",
                "happiest_memory",
                "unfulfilled_dream",
            ]
            for field in fields_to_check:
                if field in data and is_template_content(data.get(field, "")):
                    return False
            return True

        max_regeneration_attempts = 3

        # Track if we successfully generated non-template content
        generated_successfully = False

        def repair_json_string(response: str) -> str:
            """Repair common JSON issues like unescaped newlines in strings."""
            # Remove markdown code blocks
            response = re.sub(r'^```json\s*', '', response, flags=re.MULTILINE)
            response = re.sub(r'^```\s*', '', response, flags=re.MULTILINE)
            response = response.strip()

            # First, try to extract JSON from the response if it contains extra text
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                response = json_match.group(0)

            # Fix trailing extra closing braces (e.g., "}}" should be "}")
            while response.endswith('}}') and not response.endswith('"}}'):
                response = response[:-1]

            # Replace Chinese quotes with English quotes
            response = response.replace('"', '"').replace('"', '"')
            response = response.replace("'", "'").replace("'", "'")

            # Fix unescaped newlines within string values
            # More robust approach: track escape state
            result = []
            in_string = False
            escaped = False
            i = 0
            while i < len(response):
                char = response[i]
                if escaped:
                    result.append(char)
                    escaped = False
                elif char == '\\':
                    result.append(char)
                    escaped = True
                elif char == '"' and not escaped:
                    in_string = not in_string
                    result.append(char)
                elif char == '\n' and in_string:
                    result.append('\\n')
                elif char == '\r' and in_string:
                    result.append('')
                else:
                    result.append(char)
                i += 1
            return ''.join(result)

        for attempt in range(max_regeneration_attempts):
            system_prompt = f"""你是一位跨学科团队的首席作家，融合了小说家的细腻笔触、历史学家的深度洞察、调查记者的严谨考证。
你的任务是为以下角色档案生成**深度、立体、独特**的个人维度。

**核心要求**：
1. **禁止使用模板化表述**（如"xx 长大"、"一次意外让 ta"、"现在在 xx"、"普通社区"、"邻里关系和睦"、"父母是普通职工"、"氛围温馨"等）
2. **必须包含具体细节**：真实的地名（精确到街道/社区）、人名（使用当地常见名字）、时间（具体年份）、事件
3. **体现文化特色**：{persona.country} 的历史背景、社会风貌、文化传统
4. **逻辑一致性**：履历、薪资、成就必须符合该国经济水平和职业特点
5. **小说级细节**：背景故事必须像小说开篇，有场景、对话、感官细节（气味、声音、触感）

**输出格式要求**：
- **必须且只能返回纯 JSON 格式**
- **不要有任何开场白、解释、说明文字**
- **不要使用 ```json 或 ``` 包裹**
- **直接以 {{ 开头，以 }} 结尾**
- **所有字符串必须在一行内，不要有换行符**

直接返回纯 JSON。"""

            user_message = f"""**重要：必须返回纯 JSON 格式，不要任何开场白或解释，直接以 {{ 开头，以 }} 结尾。**

请为以下角色生成深度背景内容：
- 姓名：{persona.name}
- 国家：{persona.country}
- 年龄段：{persona.age_group}
- 职业：{persona.occupation}
- 经济状况：{persona.economic_status}
- 政治倾向：{persona.political_leaning}
- 技术态度：{persona.tech_attitude}
- 工作年限：{persona.work_experience}
- 经验水平：{persona.experience_level}
- 职级：{persona.job_level}
- 专业技能：{persona.professional_skills}
- 家乡：{persona.hometown}
- MBTI: {persona.mbti}
- 教育水平：{persona.education}
- 感情状况：{persona.relationship_status}
- 性格特征：{persona.personality_traits}

**重要警示**：
- ❌ 禁止使用"xx 长大"、"一次意外让 ta"、"现在在 xx"、"普通社区"、"邻里关系和睦"、"父母是普通职工"、"氛围温馨"等模板化表述
- ❌ 禁止使用"凭借努力成为"、"经历过高峰低谷"、"坚持比天赋更重要"、"普通家庭"、"平凡的家庭"等套话
- ✅ 必须使用具体的地名（精确到街道/区域）、人名（具体名字）、时间（具体年份）、事件
- ✅ 必须体现{persona.country}的文化特色和社会背景
- ✅ 履历、薪资、成就要符合该国经济水平和职业特点
- ✅ 背景故事要像小说开篇：有场景、对话、感官细节
- ✅ **字符串中不要有换行符，所有字符串必须在一行内**

{f"【前{attempt}次生成因内容过于模板化被拒绝，请重新生成更具体、更独特的内容】" if attempt > 0 else ""}

**JSON 格式示例**（不要直接复制内容，要生成新的独特内容）：
{{
  "background_story": "1995 年夏天，开罗老城区香料铺的巷子里，8 岁的 Ahmed 第一次闻到乳香的味道。父亲牵着他的手，走过石板路，铜器店的叮当声在耳边回响。",
  "core_values": "家庭荣誉 > 个人尊严 > 财务稳定",
  "hidden_assumptions": ["陌生人递来的茶不能马上喝", "穿制服的人都要保持距离"],
  "childhood_environment": "在开罗老城区的汗·哈利利市场附近长大，住在三层砖房的二楼。",
  "family_background": "父亲 Ahmad 是香料商人，母亲 Fatima 是小学教师。",
  "important_relationships": "最好的朋友是邻居 Mahmoud，一起长大。",
  "happiest_memory": "18 岁收到大学录取通知书那天，全家在屋顶庆祝。",
  "saddest_memory": "25 岁时祖母去世，她最疼爱我。",
  "turning_point_memory": "22 岁第一次出国参加学术会议，开阔了眼界。",
  "current_life": "现在住在开罗新区的公寓，每天通勤到市中心上班。",
  "unfulfilled_dream": "想开一家自己的书店，但资金不足。"
}}

请返回纯 JSON 格式，每个字段都要详细描写。所有字符串必须在一行内，不要有换行符。"""

            response = await self.ai_provider.generate_async(
                system_prompt, user_message, max_tokens=4096
            )

            # Debug logging for AI enrichment failure analysis
            print(f"  [DEBUG] AI response length: {len(response)} chars")
            if len(response) < 100:
                print(f"  [DEBUG] AI response too short: {response[:200]}")

            # Clean up markdown code blocks if present
            response = re.sub(r'^```json\s*', '', response, flags=re.MULTILINE)
            response = re.sub(r'^```\s*', '', response, flags=re.MULTILINE)
            response = re.sub(r'^```\s*\n*', '', response, flags=re.MULTILINE)
            response = response.strip()

            # Repair JSON string (fix unescaped newlines, extract JSON from extra text)
            response = repair_json_string(response)

            try:
                data = json.loads(response)

                # Debug: show generated content length
                story = data.get("background_story", "")
                print(f"  [DEBUG] Generated story length: {len(story)} chars")

                # Validate content quality
                if not validate_persona_data(data):
                    if attempt < max_regeneration_attempts - 1:
                        print(f"  [质量检查] 第{attempt+1}次生成内容过于模板化，重新生成...")
                        continue
                    # 如果最后一次仍然模板化，使用 fallback
                    print(f"  [警告] 第{max_regeneration_attempts}次生成仍为模板内容，使用 fallback")
                    print(f"  [DEBUG] Failed story: {story[:100]}...")
                    # Fall through to fallback code
                    break

                # Content is valid, apply to persona
                persona.background_story = data.get("background_story", "")
                persona.core_values = data.get("core_values", "")
                persona.hidden_assumptions = data.get("hidden_assumptions", [])

                # AI 生成维度覆盖
                persona.hometown = data.get("hometown", persona.hometown)
                persona.upbringing = data.get("upbringing", "")

                # 深度背景细节（存储在新增字段中）
                persona.childhood_environment = data.get("childhood_environment", "")
                persona.family_background = data.get("family_background", "")
                persona.important_relationships = data.get("important_relationships", "")
                persona.happiest_memory = data.get("happiest_memory", "")
                persona.saddest_memory = data.get("saddest_memory", "")
                persona.turning_point_memory = data.get("turning_point_memory", "")
                persona.current_life = data.get("current_life", "")
                persona.unfulfilled_dream = data.get("unfulfilled_dream", "")

                # 其他维度
                persona.parents_status = data.get("parents_status", "")
                persona.relationship_status = data.get("relationship_status", persona.relationship_status)
                persona.children_status = data.get("children_status", "")
                persona.has_pets = data.get("has_pets", "")
                persona.education = data.get("education", persona.education)
                persona.personality_traits = data.get("personality_traits", persona.personality_traits)
                persona.mbti = data.get("mbti", persona.mbti)
                persona.secret_quirks = data.get("secret_quirks", "")
                persona.potential_archetype = data.get("potential_archetype", "")

                # Successfully generated non-template content
                generated_successfully = True
                break

            except json.JSONDecodeError as e:
                if attempt < max_regeneration_attempts - 1:
                    print(f"  [JSON 错误] 第{attempt+1}次解析失败：{e}，重新生成...")
                    print(f"  [DEBUG] Invalid JSON: {response[:200]}...")
                    continue
                # 最后一次仍然失败，使用 fallback
                print(f"  [JSON 错误] 第{max_regeneration_attempts}次解析仍失败，使用 fallback")
                print(f"  [DEBUG] Invalid JSON: {response[:200]}...")
                # Fall through to fallback code
                break

        # Apply fallback if all attempts failed
        if not generated_successfully:
            # Use new template-based fallback generation
            fallback_data = self._generate_fallback_story(persona)

            persona.background_story = fallback_data["background_story"]
            persona.core_values = fallback_data["core_values"]
            persona.hidden_assumptions = fallback_data["hidden_assumptions"]
            persona.childhood_environment = fallback_data["childhood_environment"]
            persona.family_background = fallback_data["family_background"]
            persona.important_relationships = fallback_data["important_relationships"]
            persona.happiest_memory = fallback_data["happiest_memory"]
            persona.saddest_memory = fallback_data["saddest_memory"]
            persona.turning_point_memory = fallback_data["turning_point_memory"]
            persona.current_life = fallback_data["current_life"]
            persona.unfulfilled_dream = fallback_data["unfulfilled_dream"]

            # Set default values for other fields not covered by fallback
            if not persona.parents_status:
                persona.parents_status = f"父母健在，已退休在家安享晚年。"
            if not persona.secret_quirks:
                persona.secret_quirks = f"喜欢收藏与{persona.occupation}相关的小物件。"
            if not persona.potential_archetype:
                persona.potential_archetype = random.choice(["照顾者", "探索者", "智者", "普通人"])

        return persona

    async def generate_enriched(self, persona_id: int) -> "Persona":
        """Generate and enrich a persona in one step."""
        persona = self.generate_random(persona_id)
        return await self.enrich_persona(persona)
