# -*- coding: utf-8 -*-
# Copyright (C) Softhealer Technologies Pvt. Ltd.

{
    "name": "AI Social Media Post Generator",
    "version": "19.0.1.0.0",
    "license": "OPL-1",
    "category": "Social",
    "summary": "AI Product-first Social Media Content Generator",
    "description": "Generate Social Media Posts for Odoo Products using AI, complete with captions and images using DALL-E or Gemini, with your company's logo automatically embedded.",
    "author": "Softhealer Technologies Pvt. Ltd.",
    "website": "https://www.softhealer.com",
    "depends": [
        "social",
        "product",
        "sh_ai_base",
    ],

    "data": [
        "security/ir.model.access.csv",
        "security/sh_ai_post_generator_security.xml",
        "data/sh_ai_post_generator_data.xml",
        "views/sh_ai_llm_views.xml",
        "views/sh_social_tone_views.xml",
        "views/sh_ai_post_generator_views.xml",
        "views/social_post_views.xml",
    ],
    "installable": True,
    "application": True,
    "auto_install": False,
    "assets": {
        "web.assets_backend": [
            "sh_ai_post_generator/static/src/js/sh_boolean_toggle.js",
        ],
    },
}
