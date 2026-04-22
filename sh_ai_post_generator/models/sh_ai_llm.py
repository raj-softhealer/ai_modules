# -*- coding: utf-8 -*-
# Copyright (C) Softhealer Technologies Pvt. Ltd.

import json
import ssl
import certifi
from urllib.request import Request, urlopen
from odoo import fields, models, api, _
from odoo.exceptions import UserError, ValidationError


class ShAiLlm(models.Model):
    _inherit = 'sh.ai.llm'

    sh_social_caption_prompt = fields.Text(
        string="Global Content Prompt",
        help="General mission and personality for text generation. Product details (Name, Price, etc.) are automatically appended as context before calling the AI."
    )
    sh_social_image_prompt = fields.Text(
        string="Global Image Prompt",
        help="General style and composition instructions for image generation. Product visuals and attributes are automatically provided to the AI."
    )
    sh_is_image_model = fields.Boolean(string="Image Model", default=False)

    def _detect_provider_type(self):
        """ Override to include DALL-E in OpenAI detection """
        self.ensure_one()
        if self.provider_type == 'openrouter':
            return 'openrouter'

        model_code = (self.sh_model_code or '').lower()

        # Add dall-e to OpenAI patterns
        if any(pattern in model_code for pattern in ['gpt-', 'o1-', 'o3-', 'chatgpt', 'dall-e']):
            return 'openai'

        return super(ShAiLlm, self)._detect_provider_type()

    @api.model
    def default_get(self, fields_list):
        """ DNA Cloning Logic: Automatically inherit the Elite Persona strategy from the Master Template """
        res = super(ShAiLlm, self).default_get(fields_list)
        
        # Fetch the Global Master DNA template
        template = self.env.ref('sh_ai_post_generator.llm_master_template', raise_if_not_found=False)
        if template:
            # Only apply if the user hasn't manually provided a value
            if 'sh_social_caption_prompt' in fields_list and not res.get('sh_social_caption_prompt'):
                res['sh_social_caption_prompt'] = template.sh_social_caption_prompt
            if 'sh_social_image_prompt' in fields_list and not res.get('sh_social_image_prompt'):
                res['sh_social_image_prompt'] = template.sh_social_image_prompt
        return res

    @api.constrains('is_default', 'sh_is_image_model')
    def _check_image_model_default(self):
        for record in self:
            if record.sh_is_image_model and record.is_default:
                raise ValidationError(_("An Image Model cannot be set as the Default LLM. Defaults are reserved for text-generating models."))


    def action_fetch_openrouter_models(self):
        """ Inherit sync to also fetch image-specific models from OpenRouter """
        # 1. Base sync (Tool models)
        res = super(ShAiLlm, self).action_fetch_openrouter_models()
        self.ensure_one()
        
        if self.provider_type != 'openrouter':
            return res
            
        # 2. Image models sync
        api_key = (self.sh_api_key or '').strip()
        if not api_key:
            return res
            
        # Call OpenRouter API Specifically for Image Modalities
        request = Request(
            "https://openrouter.ai/api/v1/models?output_modalities=image",
            headers={
                "Accept": "application/json",
                "Authorization": "Bearer %s" % api_key,
                "User-Agent": "Odoo19 SH AI Post Generator",
            },
        )
        ssl_context = ssl.create_default_context(cafile=certifi.where())
        try:
            with urlopen(request, timeout=30, context=ssl_context) as response:
                response_payload = json.loads(response.read().decode("utf-8"))
            
            payloads = response_payload.get("data") or []
            if payloads:
                OpenRouterModel = self.env['sh.ai.openrouter.model'].sudo()
                for payload in payloads:
                    model_code = payload.get('id')
                    if not model_code:
                        continue
                    
                    # Update or Create
                    existing = OpenRouterModel.search([('model_code', '=', model_code)], limit=1)
                    if existing:
                        existing.sh_is_image_model = True
                    else:
                        # Prepare vals
                        vals = OpenRouterModel._prepare_openrouter_model_values(payload)
                        vals['sh_is_image_model'] = True
                        OpenRouterModel.create(vals)
        except Exception as e:
            # We don't want to break the main sync if image sync fails
            pass
            
        return res


