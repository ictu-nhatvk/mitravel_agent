from core.model_runtime.entities.model_entities import ModelFeature

ModelConfigs = {
    'seed-1-6-250615-nonthinking': {
        'req_params': {
            'max_prompt_tokens': 224000,
            'max_new_tokens': 32000,
        },
        'model_properties': {
            'context_size': 256000,
            'mode': 'chat',
        },
        'features': [
            ModelFeature.MULTI_TOOL_CALL,
            ModelFeature.TOOL_CALL,
            ModelFeature.VISION
        ]
    },
    'seed-1-6-flash-250615-nonthinking': {
        'req_params': {
            'max_prompt_tokens': 224000,
            'max_new_tokens': 32000,
        },
        'model_properties': {
            'context_size': 256000,
            'mode': 'chat',
        },
        'features': [
            ModelFeature.MULTI_TOOL_CALL,
            ModelFeature.TOOL_CALL,
            ModelFeature.VISION
        ]
    },
    'seed-1-6-250615': {
        'req_params': {
            'max_prompt_tokens': 224000,
            'max_new_tokens': 32000,
        },
        'model_properties': {
            'context_size': 256000,
            'mode': 'chat',
        },
        'features': [
            ModelFeature.MULTI_TOOL_CALL,
            ModelFeature.TOOL_CALL,
            ModelFeature.AGENT_THOUGHT,
            ModelFeature.VISION
        ]
    },
    'seed-1-6-flash-250615': {
        'req_params': {
            'max_prompt_tokens': 224000,
            'max_new_tokens': 32000,
        },
        'model_properties': {
            'context_size': 256000,
            'mode': 'chat',
        },
        'features': [
            ModelFeature.MULTI_TOOL_CALL,
            ModelFeature.TOOL_CALL,
            ModelFeature.AGENT_THOUGHT,
            ModelFeature.VISION
        ]
    },
    'skylark-pro': {
        'req_params': {
            'max_prompt_tokens': 128000,
            'max_new_tokens': 12288,
        },
        'model_properties': {
            'context_size': 128000,
            'mode': 'chat',
        },
        'features': [
            ModelFeature.MULTI_TOOL_CALL,
            ModelFeature.TOOL_CALL,
        ]
    },
    'skylark-lite': {
        'req_params': {
            'max_prompt_tokens': 32768,
            'max_new_tokens': 12288,
        },
        'model_properties': {
            'context_size': 32768,
            'mode': 'chat',
        },
        'features': [
            ModelFeature.MULTI_TOOL_CALL,
            ModelFeature.TOOL_CALL
        ]

    },
    'deepseek-r1': {
        'req_params': {
            'max_prompt_tokens': 64000,
            'max_new_tokens': 16384,
        },
        'model_properties': {
            'context_size': 64000,
            'mode': 'chat',
        },
        'features': [
            ModelFeature.MULTI_TOOL_CALL,
            ModelFeature.TOOL_CALL,
            ModelFeature.AGENT_THOUGHT
        ]
    },
    'deepseek-r1-distill-qwen-32b': {
        'req_params': {
            'max_prompt_tokens': 32000,
            'max_new_tokens': 8192,
        },
        'model_properties': {
            'context_size': 32000,
            'mode': 'chat',
        },
        'features': []
    },
    'deepseek-v3-250324': {
        'req_params': {
            'max_prompt_tokens': 128000,
            'max_new_tokens': 16384,
        },
        'model_properties': {
            'context_size': 128000,
            'mode': 'chat',
        },
        'features': [
            ModelFeature.MULTI_TOOL_CALL,
            ModelFeature.TOOL_CALL
        ],
    },
    'deepseek-v3-241226': {
        'req_params': {
            'max_prompt_tokens': 64000,
            'max_new_tokens': 8192,
        },
        'model_properties': {
            'context_size': 64000,
            'mode': 'chat',
        },
        'features': [
            ModelFeature.MULTI_TOOL_CALL,
            ModelFeature.TOOL_CALL
        ],
    },
    'kimi-k2': {
        'req_params': {
            'max_prompt_tokens': 96000,
            'max_new_tokens': 32000,
        },
        'model_properties': {
            'context_size': 128000,
            'mode': 'chat',
        },
        'features': [
            ModelFeature.MULTI_TOOL_CALL,
            ModelFeature.TOOL_CALL
        ]
    }
}
