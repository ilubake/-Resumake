# 一简 Resumake — JSON 数据模型规格

## 完整 JSON Schema

固定字段结构，简单直接。只保留 AI 优化后的最终版本。

```json
{
  "meta": {
    "target_position": "string — 目标岗位名",
    "target_jd": "string | null — JD 原文（可选）",
    "template": "string — 模板名，默认 'classic'",
    "language": "string — 'zh' | 'en'",
    "layout_mode": "string — 'comfortable' | 'standard' | 'compact'"
  },

  "basic_info": {
    "name": "string — 姓名",
    "phone": "string — 电话",
    "email": "string — 邮箱",
    "location": "string | null — 城市",
    "links": [
      {
        "label": "string — 链接名称 (如 GitHub/博客)",
        "url": "string — URL"
      }
    ]
  },

  "summary": "string | null — 个人摘要，最多 150 字",

  "work_experience": [
    {
      "company": "string — 公司名",
      "position": "string — 职位",
      "start_date": "string — 开始时间 (如 '2022-03')",
      "end_date": "string — 结束时间 (如 '至今' 或 '2024-01')",
      "location": "string | null — 工作地点",
      "bullets": ["string — 工作成果描述，STAR 法则优化后"]
    }
  ],

  "projects": [
    {
      "name": "string — 项目名",
      "role": "string | null — 角色",
      "start_date": "string | null — 开始时间",
      "end_date": "string | null — 结束时间",
      "tech_stack": ["string — 技术栈标签"],
      "bullets": ["string — 项目成果描述"]
    }
  ],

  "education": [
    {
      "school": "string — 学校名",
      "major": "string — 专业",
      "degree": "string — 学位 (本科/硕士/博士/...)",
      "start_date": "string — 开始时间",
      "end_date": "string — 结束时间",
      "gpa": "string | null — GPA",
      "highlights": ["string — 荣誉/奖项"]
    }
  ],

  "skills": {
    "categories": [
      {
        "name": "string — 技能类别名 (如 编程语言/框架/数据库)",
        "items": ["string — 具体技能"]
      }
    ]
  },

  "additional": [
    {
      "category": "string — 附加类别名 (如 证书/语言/获奖)",
      "items": ["string — 具体条目"]
    }
  ]
}
```

## 示例数据

```json
{
  "meta": {
    "target_position": "高级后端工程师",
    "target_jd": null,
    "template": "classic",
    "language": "zh",
    "layout_mode": "comfortable"
  },
  "basic_info": {
    "name": "张三",
    "phone": "138-0000-1234",
    "email": "zhangsan@email.com",
    "location": "上海",
    "links": [
      {"label": "GitHub", "url": "https://github.com/zhangsan"}
    ]
  },
  "summary": "5年后端开发经验，专注分布式系统与高并发架构，曾主导日均千万级请求的核心系统重构，性能提升60%。",
  "work_experience": [
    {
      "company": "某科技有限公司",
      "position": "高级后端工程师",
      "start_date": "2022-03",
      "end_date": "至今",
      "location": "上海",
      "bullets": [
        "主导订单系统微服务重构，拆分为12个微服务，可用性从99.5%提升至99.99%",
        "设计分布式缓存方案，核心接口响应时间从200ms降至35ms，降幅82%"
      ]
    }
  ],
  "projects": [
    {
      "name": "智能推荐引擎",
      "role": "技术负责人",
      "start_date": "2023-06",
      "end_date": "2023-12",
      "tech_stack": ["Python", "TensorFlow", "Redis", "Kafka"],
      "bullets": [
        "从零设计实时推荐系统，支持千万级用户个性化推荐，CTR 提升23%"
      ]
    }
  ],
  "education": [
    {
      "school": "某某大学",
      "major": "计算机科学与技术",
      "degree": "本科",
      "start_date": "2015-09",
      "end_date": "2019-06",
      "gpa": "3.8/4.0",
      "highlights": ["校级优秀毕业论文"]
    }
  ],
  "skills": {
    "categories": [
      {"name": "编程语言", "items": ["Python", "Java", "Go"]},
      {"name": "框架与工具", "items": ["Spring Boot", "Docker", "Kubernetes"]},
      {"name": "数据库", "items": ["MySQL", "Redis", "MongoDB"]}
    ]
  },
  "additional": [
    {"category": "证书", "items": ["AWS Solutions Architect Professional"]},
    {"category": "语言", "items": ["英语 (流利)"]}
  ]
}
```

## 设计原则

1. **日期用字符串** — 不用 Date 类型，渲染层负责格式化显示
2. **bullets 是终态** — 已经是 AI 优化后的措辞，渲染层直接用
3. **links 用 label+url** — 灵活支持任意链接类型
4. **additional 开放式** — 不同人有不同附加模块
5. **null 表示可选** — 可选字段为 null 时渲染层跳过该模块