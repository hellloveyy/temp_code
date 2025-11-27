# 各种模型厂商，以及模型配置项
Config_model = {
    "openrouter": {
        "文本":{
            "model_name" : "anthropic/claude-sonnet-4",
            "url": "https://openrouter.ai/api/v1",
            "api_key": "",
        },
    },
    
    "zoopcool": {   
        # 包含default和官方渠道
        "gpt-image-1":{
            "model_name" : "gpt-image-1",
            "url": "https://api.zoopcool.com/v1/images/generations",
            "api_key": "",
        },
        "gpt-image-1-public":{
            "model_name" : "gpt-image-1",
            "url": "https://api.zoopcool.com/v1/images/generations",
            "api_key": "",
        },
    },

    "302":{
        "图像":{
            "model_name" : "gpt-image-1",
            "url": "https://api.302.ai/v1/images/generations",
            "api_key": "",
        },
        "文本":{
            "model_name" : "claude-sonnet-4-20250514",
            "url": "https://api.302.ai/v1/chat/completions",
            "api_key": "",
        }
    },

    "volcengine":{
        "flash-public":{
            "model_name" : "doubao-seed-1-6-flash-250715",
            "url": "https://ark.cn-beijing.volces.com/api/v3",
            "api_key": "",
        },
        "thinking":{
            "model_name" : "doubao-seed-1-6-thinking-250715",
            "url": "https://ark.cn-beijing.volces.com/api/v3",
            "api_key": "",
        },
        "thinking-public":{
            "model_name" : "doubao-seed-1-6-thinking-250715",
            "url": "https://ark.cn-beijing.volces.com/api/v3",
            "api_key": "",
        },
        "doubao-seedream-4-0-250828-public":{
            "model_name" : "doubao-seedream-4-0-250828",
            "url": "https://ark.cn-beijing.volces.com/api/v3",
            "api_key": "",
        }
    },
    "aliyun":{
        "qwen3-max-public":{
            "model_name" : "qwen3-max",
            "url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
            "api_key": "",
        }
    },
    "cerebras":{
        "gpt-oss-120b":{
            "model_name" : "openai/gpt-oss-120b",
            "url": "https://openrouter.ai/api/v1/chat/completions",
            "api_key": "",
        },
        "qwen3-235b-a22b-thinking-2507":{
            "model_name" : "qwen/qwen3-235b-a22b-thinking-2507",
            "url": "https://openrouter.ai/api/v1/chat/completions",
            "api_key": "",
        },
    },
    "Grop":{    
        "gpt-oss-120b":{
            "model_name" : "openai/gpt-oss-120b",
            "url": "https://openrouter.ai/api/v1/chat/completions",
            "api_key": "",
        },
        "qwen3-235b-a22b-thinking-2507":{
            "model_name" : "qwen3-235b-a22b-thinking-2507",
            "url": "https://api.groq.com/openai/v1/chat/completions",
            "api_key": "",
        },
    },
    "kimi":{
        "k2":{
            "model_name" : "kimi-k2-0711-preview",
            "url": "https://api.moonshot.cn/v1",
            "api_key": "",
        },
        "k2-turbo":{
            "model_name" : "kimi-k2-turbo-preview",
            "url": "https://api.moonshot.cn/v1",
            "api_key": "",
        },
        "k2-turbo-public":{
            "model_name" : "kimi-k2-turbo-preview",
            "url": "https://api.moonshot.cn/v1",
            "api_key": "",
        },
    },
    "seeda":{
        "seeda-3-12b":{
            "model_name" : "seeda-3-12b",
            "url": "https://api.seede.ai",
            "api_key": "",
        },
    },
    "qiniu":{
        "claude-4.0-sonnet":{
            "model_name" : "claude-4.0-sonnet",
            "url": "https://openai.qiniu.com/v1",
            "api_key": "",
        },
        "claude-4.0-sonnet-public":{
            "model_name" : "claude-4.0-sonnet",
            "url": "https://openai.qiniu.com/v1",
            "api_key": "",
        },
    },
    "gemini":{
        "gemini-2.5-pro":{
            "model_name" : "gemini-2.5-pro",
            "url": "https://generativelanguage.googleapis.com/v1beta/openai/",
            "api_key": "",
        },
    },
    "evolink":{
        "gpt-4o-image":{
            "model_name" : "gpt-4o-image",
            "url": "https://api.evolink.ai/v1/images/generations",
            "api_key": "",
        },
        "gpt-4o-image-public":{
            "model_name" : "gpt-4o-image",
            "url": "https://api.evolink.ai/v1/images/generations",
            "api_key": "",
        },
        "doubao-seedream-4.0-public":{
            "model_name" : "doubao-seedream-4.0",
            "url": "https://api.evolink.ai/v1/images/generations",
            "api_key": "",
        },
        "gemini-2.5-flash-image-public":{
            "model_name" : "gemini-2.5-flash-image",
            "url": "https://api.evolink.ai/v1/images/generations",
            "api_key": "",
        }
    },
    "t8":{
        "gemini-3-pro-image-preview":{
            "model_name" : "gemini-3-pro-image-preview",
            "url": "https://ai.t8star.cn/v1/chat/completions",
            "api_key": "",
        },
    },
    "tuzi":{
        "gpt-4o-image":{
            "model_name" : "gpt-4o-image",
            "url": "https://api.tuzi.ai/v1/images/generations",
            "api_key": "",
        },
    },
}