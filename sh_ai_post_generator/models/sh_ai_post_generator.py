# -*- coding: utf-8 -*-
# Copyright (C) Softhealer Technologies Pvt. Ltd.

import string
import io
import json
import base64
from PIL import Image
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

from odoo import api, fields, models, _
from odoo.exceptions import UserError
import logging
import traceback

_logger = logging.getLogger(__name__)



class ShAiPostGenerator(models.Model):
    _name = 'sh.ai.post.generator'
    _description = 'AI Social Media Post Generator'
    _order = 'id desc'

    name = fields.Char(string='Reference', required=True, copy=False, readonly=True, index=True, default=lambda self: _('New'))
    
    sh_product_id = fields.Many2one('product.template', string='Product')
    sh_product_price = fields.Float(related='sh_product_id.list_price', string='Price', readonly=True)
    sh_product_description = fields.Text(related='sh_product_id.description_sale', string='Description', readonly=True)
    sh_product_category = fields.Char(related='sh_product_id.categ_id.name', string='Category', readonly=True)
    
    company_id = fields.Many2one('res.company', string='Company', required=True, default=lambda self: self.env.company)
    sh_company_logo = fields.Binary(related='company_id.logo', string='Company Logo', readonly=True)
    
    sh_product_img = fields.Binary(related="sh_product_id.image_1024", string="Product Image")
    sh_reference_image_ids = fields.Many2many('ir.attachment', relation="sh_ai_post_ref_img_rel", string="Reference Images", help="Attach reference images for the AI to get more precise output styles.")

    
    sh_product_attributes = fields.Text(string='Key Info', help="Enter any custom features or bullet points to include in the generated content.")

    
    sh_llm_id = fields.Many2one('sh.ai.llm', string='Text Model', 
        required=False, 
        domain=[('sh_is_image_model', '=', False)],
        default=lambda self: self.env['sh.ai.llm'].search([('active','=',True), ('is_default','=',True), ('sh_is_image_model', '=', False)], limit=1))


    
    sh_provider_type = fields.Selection([
        ('direct', 'Direct'),
        ('openrouter', 'OpenRouter')
    ], string='Image Source', default='direct', required=True)


    sh_direct_model_id = fields.Many2one('sh.ai.llm', string='Image Model', 
        domain=[('sh_is_image_model', '=', True)])

        
    sh_openrouter_model_id = fields.Many2one('sh.ai.openrouter.model', string='Image Model', 
        domain=[('sh_is_image_model', '=', True)])


    sh_platform_id = fields.Many2one('social.media', string='Platform')
    sh_tone_id = fields.Many2one('sh.social.tone', string='Tone', required=False)
    
    sh_generated_caption = fields.Text(string='Generated Description')
    sh_generated_image_ids = fields.Many2many('ir.attachment', string='Generated Images')
    sh_post_type = fields.Selection(selection=[
            ("product_service", "Product/Service"),
            ("normal", "Normal"),
            ], string="Post type")
    sh_content_type = fields.Selection(selection=[
            ("only_content", "Only Content"),
            ("only_image", "Only Image"),
            ("content_and_image", "Content and Image"),
            ], string="Content Type", default="content_and_image")
    sh_caption_prompt = fields.Text(string="Description Prompt")
    sh_image_prompt = fields.Text(string="Image Prompt")
    sh_social_media_ids = fields.Many2many('social.media', string="Social Media Platforms")

    sh_image_size = fields.Selection([
        ('1:1', 'Square (1:1)'),
        ('4:3', 'Classic (4:3)'),
        ('3:4', 'Classic Vertical (3:4)'),
        ('16:9', 'Wide (16:9)'),
        ('9:16', 'Tall (9:16)'),
        ('21:9', 'Ultrawide (21:9)'),
        ('3:2', 'Photo (3:2)'),
        ('2:3', 'Photo Vertical (2:3)'),
        ('4:5', 'Portrait Pro (4:5)'),
        ('5:4', 'Landscape Pro (5:4)'),
        ('4:1', 'Banner (4:1)'),
        ('1:4', 'Vertical Banner (1:4)'),
        ('8:1', 'Panoramic (8:1)'),
        ('1:8', 'Extreme Vertical (1:8)')
    ], string="Image Size", default="4:3")

    sh_resolution_warning = fields.Text(compute='_compute_sh_resolution_warning', string="Resolution Warning")

    company_id = fields.Many2one('res.company', string='Company', required=True, default=lambda self: self.env.company)
    state = fields.Selection([
        ('draft', 'Preparation'),
        ('in_review', 'In-Review'),
        ('finalized', 'Finalized'),
    ], string='Status', default='draft', readonly=False, copy=False, index=True)
    sh_error_log_count = fields.Integer(compute='_compute_sh_error_log_count', string="Error Log Count")

    @api.depends('sh_image_size', 'sh_direct_model_id', 'sh_openrouter_model_id', 'sh_provider_type')
    def _compute_sh_resolution_warning(self):
        for record in self:
            warning = False
            if not warning:
                 warning = _("If the selected image model does not support the chosen image size, it will be automatically adjusted to a supported size.")
            
            record.sh_resolution_warning = warning

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', _('New')) == _('New'):
                vals['name'] = self.env['ir.sequence'].next_by_code('sh.ai.post.generator') or _('New')
        return super(ShAiPostGenerator, self).create(vals_list)


    def _compute_sh_error_log_count(self):
        for record in self:
            # Match logs based on the structured message pattern used in _log_ai_error
            count = self.env['ir.logging'].search_count([
                ('name', '=', 'sh.ai.post.generator'),
                ('message', 'like', f'[{record._name},{record.id}]')
            ])
            record.sh_error_log_count = count

    def action_view_ai_logs(self):
        """ Opens the centralized ir.logging view filtered for this record """
        self.ensure_one()
        return {
            'name': _('AI Generation Logs'),
            'type': 'ir.actions.act_window',
            'res_model': 'ir.logging',
            'view_mode': 'list,form',
            'domain': [('name', '=', 'sh.ai.post.generator'), ('message', 'like', f'[{self._name},{self.id}]')],
            'target': 'current',
        }

    def _log_ai_error(self, func_name, traceback_str):
        """ Internal helper to write a technical log into ir.logging """
        self.ensure_one()
        log_vals = {
            'name': 'sh.ai.post.generator',
            'type': 'server',
            'dbname': self.env.cr.dbname,
            'level': 'error',
            'message': f"[{self._name},{self.id}] Error in {func_name}:\n\n{traceback_str}",
            'path': 'sh_ai_post_generator.py',
            'func': func_name,
            'line': '0', # Could be dynamic if needed
        }
        # Use a separate cursor to ensure the log is committed even if the main transaction rolls back
        with self.pool.cursor() as new_cr:
            new_self = self.with_env(self.env(cr=new_cr))
            new_self.env['ir.logging'].create(log_vals)

    def _get_description_prompt(self):
        self.ensure_one()
        return self.sh_llm_id.sh_social_caption_prompt or ""


    def action_generate_description(self):
        self.ensure_one()
        if not self.sh_llm_id:
            raise UserError(_("Please select an AI Provider."))
            
        if self.sh_post_type == 'normal':
            if not self.sh_caption_prompt:
                raise UserError(_("Please enter a content description/prompt."))
            
            tone_instruction = self.sh_tone_id.sh_prompt_instruction or 'Professional'
            hashtag_instruction = "\n\n### HASHTAG STRATEGY ###\nInclude a professional mix of 5-10 relevant and trending hashtags to maximize reach. Avoid generic tags; prioritize niche-specific discoverability."
            user_prompt = f"{self.sh_caption_prompt}\n\nTone: {tone_instruction}\n{hashtag_instruction}"

            messages = [
                {"role": "user", "content": user_prompt}
            ]
            
        else:
            if not self.sh_product_id:
                raise UserError(_("Please select a product."))
            
            instruction_prompt = self._get_description_prompt()
            tone_instruction = self.sh_tone_id.sh_prompt_instruction or 'Professional'
            
            # Platform Intelligence Context
            platforms = self.sh_social_media_ids.mapped('name')
            platform_info_context = f"- Platforms: {', '.join(platforms) if platforms else 'General Social Media'}\n"
            if platforms:
                if any(p in ['Instagram', 'FB', 'Facebook'] for p in platforms):
                    platform_info_context += "- Tip: Use engaging emojis and space separators.\n"
                if 'LinkedIn' in platforms:
                    platform_info_context += "- Tip: Use professional tone and highlight features with bullet points.\n"
            
            # Mandatory Structured Context
            product_info = f"\n\n### GENERATION PARAMETERS ###\n"
            product_info += f"- Tone: {tone_instruction}\n"
            product_info += platform_info_context
            product_info += f"\n### PRODUCT DATA ###\n"
            product_info += f"- Name: {self.sh_product_id.name}\n"
            product_info += f"- Category: {self.sh_product_category or 'N/A'}\n"
            product_info += f"- Price: {self.sh_product_price}\n"
            if self.sh_product_description:
                product_info += f"- Description: {self.sh_product_description}\n"
            if self.sh_product_attributes:
                product_info += f"- Highlights: {self.sh_product_attributes}\n"
            
            # structural_constraints = "\n\n### MANDATORY ODOO-READY STRUCTURE ###\n" \
            #                          "- NO MARKDOWN: Never use asterisks (**) or hashes (#) within the caption.\n" \
            #                          "- HEADERS: Use CAPITAL LETTERS for section titles (e.g. FEATURES: instead of **Features**).\n" \
            #                          "- LISTS: Use emojis like ✅, 🔹, or ✨ for bullet points—never use asterisks (*) or dashes (-).\n" \
            #                          "- READY-TO-POST: Output ONLY the final caption text ready for copy-paste.\n" \
            #                          "- NO metadata, NO conversational filler, and NO introductory text.\n"
            
            structural_constraints = "\n\n### MANDATORY STRUCTURAL CONSTRAINTS ###\n" \
                                     "- NO META-LABELS: Never include labels like 'HOOK:', 'BODY:', 'HIGHLIGHTS:', or 'CTA:' in your response.\n" \
                                     "- CLEAN OUTPUT: Provide ONLY the final, formatted social media caption text.\n" \
                                     "- FLOW: Use spaces and emojis for structure, but do not title the sections.\n"

            user_content = f"Generate a high-engaging social media post for {self.sh_product_id.name}."

            messages = [
                {"role": "system", "content": instruction_prompt + product_info + structural_constraints},
                {"role": "user", "content": user_content}
            ]

        _logger.info("\n\n=== AI CAPTION PROMPT ===\n%s\n=========================\n\n", messages)


        
        # Use provider_type to determine API call
        provider_type = self.sh_llm_id.provider_type or self.sh_llm_id._detect_provider_type()
        api_key = self.sh_llm_id.sh_api_key
        model_code = self.sh_llm_id.sh_model_code
        
        # API Guard Validation
        if not api_key or any(placeholder in api_key for placeholder in ['Enter your', 'Paste your']):
             raise UserError(_("Please configure a valid API Key for '%s' in AI Configuration before generating content.") % self.sh_llm_id.name)
        
        try:
            if provider_type == 'openai' or (provider_type == 'direct' and 'gpt' in model_code.lower()):
                result_text = self._call_openai_chat(api_key, model_code, messages)
            elif provider_type == 'gemini' or (provider_type == 'direct' and 'gemini' in model_code.lower()):
                result_text = self._call_gemini_chat(api_key, model_code, messages)
            elif provider_type == 'openrouter':
                result_text = self._call_openrouter_chat(api_key, model_code, messages)
            else:
                # Default to openrouter/openai style request
                result_text = self._call_openai_chat(api_key, model_code, messages)
                
            if result_text:
                self.sh_generated_caption = result_text.strip()
            if self.state == 'draft':
                self.state = 'in_review'
            
            self._update_record_name()
            
            
        except Exception as e:
            full_trace = traceback.format_exc()
            _logger.error("Caption Generation Error:\n%s", full_trace)
            self._log_ai_error('action_generate_description', full_trace)
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Caption Generation Failed'),
                    'message': _('Technical details have been logged. Use the "Error Logs" smart button to view them.'),
                    'type': 'danger',
                    'sticky': False,
                }
            }



    def _update_record_name(self):
        """ Internal helper to professionally name the record based on context """
        self.ensure_one()
        if self.name == _('New') or (self.name and self.name.startswith('AI/')):
            if self.sh_post_type == 'product_service' and self.sh_product_id:
                self.name = f"Post: {self.sh_product_id.name}"
            elif self.sh_post_type == 'normal' and self.sh_caption_prompt:
                snippet = self.sh_caption_prompt[:40].replace('\n', ' ')
                self.name = f"Post: {snippet}..."

    def action_generate_image(self):
        self.ensure_one()
        
        # We allow generation without sh_llm_id if it's only an image post
        # Validation will happen later during credential resolution
            
        if self.sh_post_type == 'normal':
            if not self.sh_image_prompt:
                raise UserError(_("Please enter an image description/prompt."))
            prompt = self.sh_image_prompt
        else:
            if not self.sh_product_id:
                raise UserError(_("Please select a product."))
            
            # Dynamic Context Injection (No placeholders)
            # Reference-First Strategy: Ignore linguistic tone, prioritize visual consistency.
            prompt = self.sh_llm_id.sh_social_image_prompt if self.sh_llm_id else ""
            
            img_context = f"\n### PRODUCT DATA ###\n"
            img_context += f"- Name: {self.sh_product_id.name}\n"
            if self.sh_product_category:
                img_context += f"- Category: {self.sh_product_category}\n"
            if self.sh_product_description:
                img_context += f"- Description: {self.sh_product_description}\n"
            if self.sh_product_attributes:
                img_context += f"- Highlights: {self.sh_product_attributes}\n"
                
            prompt += img_context

        # --- Multi-Ratio Composition Logic (Linguistic Steering) ---
        ratio = self.sh_image_size or "4:3"
        size_instruction = f"\n\n### MANDATORY VISUAL COMPOSITION: {ratio} ###\n" \
                           f"- Masterfully arrange and frame all visual elements to fill a {ratio} composition.\n" \
                           f"- Ensure the spatial balance is perfectly optimized for {ratio} proportions.\n"
        
        if any(r in ratio for r in ['1:4', '1:8', '9:16', '3:4', '2:3', '4:5']):
            size_instruction += "- Emphasis: This is a vertical composition. Prioritize vertical alignment.\n"
        elif any(r in ratio for r in ['4:1', '8:1', '16:9', '4:3', '3:2', '21:9', '5:4']):
            size_instruction += "- Emphasis: This is a horizontal composition. Prioritize cinematic width.\n"

        prompt += size_instruction
        
        # Collect Reference Images
        reference_images = []
        if self.sh_post_type == 'product_service' and self.sh_product_id.image_1024:
            reference_images.append(self.sh_product_id.image_1024)
        
        for ref_img_attach in self.sh_reference_image_ids:
            if ref_img_attach.datas:
                reference_images.append(ref_img_attach.datas)
        
        _logger.info("\n\n=== AI IMAGE PROMPT ===\nPrompt: %s\nReference Images Count: %s\n=======================\n\n", prompt, len(reference_images))
        
        # Resolve Provider credentials and model
        api_key = False
        provider_type = False
        model_code = False
        target_model_name = ""

        if self.sh_provider_type == 'direct':
            if not self.sh_direct_model_id:
                raise UserError(_("Please select a Direct Image Model."))
            target_model = self.sh_direct_model_id
            api_key = target_model.sh_api_key
            model_code = target_model.sh_model_code
            provider_type = target_model._detect_provider_type()
            target_model_name = target_model.name
        else:
            if not self.sh_openrouter_model_id:
                raise UserError(_("Please select an OpenRouter Image Model."))
            target_model = self.sh_openrouter_model_id
            model_code = target_model.model_code
            provider_type = 'openrouter'
            target_model_name = target_model.name

            # Automated Credential Discovery: Prefer text model, fallback to search[limit=1]
            api_key = False
            if self.sh_llm_id and (self.sh_llm_id.provider_type == 'openrouter' or self.sh_llm_id._detect_provider_type() == 'openrouter'):
                api_key = self.sh_llm_id.sh_api_key
            
            if not api_key:
                or_provider = self.env['sh.ai.llm'].search([
                    ('active', '=', True),
                    ('sh_api_key', '!=', False),
                    ('sh_api_key', 'not ilike', 'Enter your'),
                    ('sh_api_key', 'not ilike', 'Paste your'),
                    '|', ('provider_type', '=', 'openrouter'), ('sh_model_code', 'like', 'openrouter')
                ], limit=1)
                if or_provider:
                    api_key = or_provider.sh_api_key
                    _logger.debug("OpenRouter Credentials: Found background provider '%s'", or_provider.name)
        
        if not api_key or any(placeholder in api_key for placeholder in ['Enter your', 'Paste your']):
             raise UserError(_("Please configure a valid API Key for '%s' in AI Configuration before generating content.") % target_model_name)

        _logger.info("AI Image Generation Started: Provider=%s, Model=%s", provider_type, model_code)

        try:
            image_base64 = False
            
            size_map = {
                '1:1': '1024x1024',
                '9:16': '1024x1792',
                '16:9': '1792x1024',
                # Map others to closest DALL-E 3 support
                '1:4': '1024x1792', '1:8': '1024x1792', '3:4': '1024x1792', '2:3': '1024x1792', '4:5': '1024x1792',
                '4:1': '1792x1024', '8:1': '1792x1024', '4:3': '1792x1024', '3:2': '1792x1024', '21:9': '1792x1024', '5:4': '1792x1024'
            }

            if provider_type == 'openai' or (provider_type == 'direct' and ('gpt' in model_code.lower() or 'dall-e' in model_code.lower())):
                # DALL-E resolution logic (Version-aware)
                target_size = size_map.get(self.sh_image_size, '1024x1024')
                if 'dall-e-2' in model_code.lower() and target_size != '1024x1024':
                    _logger.warning("DALL-E 2 detected: Downgrading resolution to 1024x1024 for compatibility.")
                    target_size = '1024x1024'
                
                image_base64 = self._call_openai_image(api_key, model_code, prompt, size=target_size)
            elif provider_type == 'gemini' or (provider_type == 'direct' and 'gemini' in model_code.lower()):
                image_base64 = self._call_gemini_image(api_key, model_code, prompt, reference_images=reference_images, aspect_ratio=self.sh_image_size)
            elif provider_type == 'openrouter':
                image_base64 = self._call_openrouter_image(api_key, model_code, prompt, size=size_map.get(self.sh_image_size, '1024x1024'))

            else:
                raise UserError(_("Provider type '%s' is not supported for image generation.") % provider_type)

                
            if image_base64:
                branded_image = self._apply_logo_branding(image_base64)
                
                name_prefix = self.sh_product_id.name if (self.sh_post_type == 'product_service' and self.sh_product_id) else 'normal_post'
                attachment = self.env['ir.attachment'].create({
                    'name': f"ai_post_{name_prefix}.jpg",
                    'type': 'binary',
                    'datas': branded_image,
                    'res_model': self._name,
                    'res_id': self.id,
                    'mimetype': 'image/jpeg'
                })
                self.sh_generated_image_ids = [(4, attachment.id)]
                if self.state == 'draft':
                    self.state = 'in_review'
                
                
                self._update_record_name()
                
            
        except Exception as e:
            full_trace = traceback.format_exc()
            _logger.error("Image Generation Error:\n%s", full_trace)
            self._log_ai_error('action_generate_image', full_trace)
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Image Generation Failed'),
                    'message': _('Technical details have been logged. Use the "AI Logs" button to view them.'),
                    'type': 'danger',
                    'sticky': False,
                }
            }

    def action_finalize(self):
        self.ensure_one()
        self.state = 'finalized'

    def action_set_to_draft(self):
        self.ensure_one()
        self.state = 'draft'

    def _apply_logo_branding(self, image_base64):
        """ Overlays the company logo at the top-left corner (10% width) AND ensures JPEG format """
        company_logo = self.sh_company_logo or self.env.company.logo
        
        try:
            # Decode the generated image
            img_data = base64.b64decode(image_base64)
            img = Image.open(io.BytesIO(img_data)).convert("RGBA")
            
            if company_logo:
                # Decode logo
                logo_data = base64.b64decode(company_logo)
                logo = Image.open(io.BytesIO(logo_data)).convert("RGBA")
                
                # Calculate 10% width for logo
                target_width = int(img.width * 0.10)
                if target_width > 0:
                    aspect_ratio = logo.height / logo.width
                    target_height = int(target_width * aspect_ratio)
                    logo = logo.resize((target_width, target_height), Image.LANCZOS)
                    # Paste logo top-left with 20px padding
                    padding = 20
                    img.alpha_composite(logo, dest=(padding, padding))
            
            # ALWAYS Convert back to base64 as JPEG (even if no logo was applied)
            buffered = io.BytesIO()
            img.convert("RGB").save(buffered, format="JPEG", quality=95)
            return base64.b64encode(buffered.getvalue())
            
        except Exception as e:
            # Final fallback: Try simple conversion to JPEG without any bells and whistles
            try:
                img_data = base64.b64decode(image_base64)
                img = Image.open(io.BytesIO(img_data)).convert("RGB")
                buffered = io.BytesIO()
                img.save(buffered, format="JPEG", quality=95)
                return base64.b64encode(buffered.getvalue())
            except:
                _logger.error("Final Image Normalization Failed: %s", str(e))
                return image_base64

    # --- API Client Helpers ---

    def _call_openai_chat(self, api_key, model, messages):
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        }
        data = json.dumps({
            "model": model,
            "messages": messages
        }).encode("utf-8")
        req = Request("https://api.openai.com/v1/chat/completions", data=data, headers=headers)
        try:
            with urlopen(req, timeout=60) as response:
                res = json.loads(response.read().decode("utf-8"))
                return res['choices'][0]['message']['content']
        except HTTPError as e:
            error_msg = e.read().decode("utf-8")
            _logger.error("OpenAI API Error: %s", error_msg)
            raise UserError(_("OpenAI Provider Error: %s") % error_msg)


    def _call_openrouter_chat(self, api_key, model, messages):
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        }
        data = json.dumps({
            "model": model,
            "messages": messages
        }).encode("utf-8")
        req = Request("https://openrouter.ai/api/v1/chat/completions", data=data, headers=headers)
        try:
            with urlopen(req, timeout=60) as response:
                res = json.loads(response.read().decode("utf-8"))
                return res['choices'][0]['message']['content']

        except HTTPError as e:
            error_msg = e.read().decode("utf-8")
            _logger.error("OpenRouter API Error: %s", error_msg)
            raise UserError(_("OpenRouter Provider Error: %s") % error_msg)


    def _call_gemini_chat(self, api_key, model, messages):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        headers = {"Content-Type": "application/json"}
        
        # Convert standard messages to Gemini format (including multimodal JSON lists)
        contents = []
        for msg in messages:
            role = "user" if msg["role"] in ["user", "system"] else "model"
            if isinstance(msg["content"], list):
                parts = []
                for item in msg["content"]:
                    if isinstance(item, dict) and item.get("type") == "text":
                        parts.append({"text": item["text"]})
                    elif isinstance(item, dict) and item.get("type") == "image_url":
                        b64_data = item["image_url"]["url"].split("base64,")[-1]
                        parts.append({
                            "inlineData": {
                                "mimeType": "image/jpeg",
                                "data": b64_data
                            }
                        })
                contents.append({"role": role, "parts": parts})
            else:
                contents.append({"role": role, "parts": [{"text": msg["content"]}]})

            
        data = json.dumps({"contents": contents}).encode("utf-8")
        req = Request(url, data=data, headers=headers)
        try:
            with urlopen(req, timeout=60) as response:
                res = json.loads(response.read().decode("utf-8"))
                return res['candidates'][0]['content']['parts'][0]['text']

        except HTTPError as e:
            error_msg = e.read().decode("utf-8")
            _logger.error("Gemini API Error: %s", error_msg)
            raise UserError(_("Gemini Provider Error: %s") % error_msg)


    def _call_openai_image(self, api_key, model, prompt, size="1024x1024"):
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        }
        data = json.dumps({
            "model": model,
            "prompt": prompt,
            "n": 1,
            "size": size,
            "response_format": "b64_json"
        }).encode("utf-8")
        url = "https://api.openai.com/v1/images/generations"
        _logger.info("Calling OpenAI Image API: URL=%s | Model=%s", url, model)
        req = Request(url, data=data, headers=headers)

        try:
            with urlopen(req, timeout=60) as response:
                res = json.loads(response.read().decode("utf-8"))
                return res['data'][0]['b64_json'].encode('utf-8')

        except HTTPError as e:
            error_msg = e.read().decode("utf-8")
            _logger.error("OpenAI Image Error: %s", error_msg)
            raise UserError(_("OpenAI Image Error: %s") % error_msg)


    def _call_gemini_image(self, api_key, model, prompt, reference_images=None, aspect_ratio="1:1"):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        _logger.info("Calling Gemini Image API: URL=%s | Model=%s", url, model)
        headers = {"Content-Type": "application/json"}

        # Multimodal structure allows text prompt + reference images
        parts = [{"text": prompt}]
        if reference_images:
            for img_data in reference_images:
                # Ensure it's string format for JSON
                b64_str = img_data.decode('utf-8') if isinstance(img_data, bytes) else img_data
                parts.append({
                    "inlineData": {
                        "mimeType": "image/jpeg",
                        "data": b64_str
                    }
                })

        data_payload = {
            "contents": [{
                "parts": parts
            }],
            "generationConfig": {
                "responseModalities": ["Text", "Image"]
            }
        }
        data = json.dumps(data_payload).encode("utf-8")
        
        req = Request(url, data=data, headers=headers)

        try:
            with urlopen(req, timeout=60) as response:
                res = json.loads(response.read().decode("utf-8"))
                # Imagen 3/4 via generateContent returns the image as a blob in the parts

                if 'candidates' in res and res['candidates']:
                    parts = res['candidates'][0].get('content', {}).get('parts', [])
                    for part in parts:
                        if 'inlineData' in part:
                            return part['inlineData']['data'].encode('utf-8')
                return False
        except HTTPError as e:
            error_msg = e.read().decode("utf-8")
            _logger.error("Gemini Image Error: %s", error_msg)
            raise UserError(_("Gemini Image Error: %s") % error_msg)



    def _call_openrouter_image(self, api_key, model, prompt, size="1024x1024"):
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
            # "HTTP-Referer": "https://odoo.com", # Optional, but recommended by OpenRouter
            "X-Title": "Odoo AI Post Generator"
        }
        data_payload = {
            "model": model,
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "modalities": ["image"]
        }
        data = json.dumps(data_payload).encode("utf-8")
        url = "https://openrouter.ai/api/v1/chat/completions"
        _logger.info("\n\n Calling OpenRouter Unified API: URL=%s | Model=%s", url, model)
        
        req = Request(url, data=data, headers=headers)

        try:
            with urlopen(req, timeout=90) as response:
                res = json.loads(response.read().decode("utf-8"))
                
                # OpenRouter returns image data in the message content as a Data URL
                if 'choices' in res and res['choices']:
                    message = res['choices'][0].get('message', {})
                    
                    # 1. Check dedicated 'images' key (Common in some OpenRouter Multimodal responses)
                    images = message.get('images', [])
                    if isinstance(images, list) and images:
                        for img_block in images:
                            if img_block.get('type') == 'image_url':
                                url_data = img_block.get('image_url', {}).get('url', '')
                                if ',' in url_data:
                                    # Split data:image/png;base64,XXXX and return XXXX
                                    return url_data.split(',')[1].encode('utf-8')

                    # 2. Check OpenAI-style 'content' list
                    content = message.get('content')
                    
                    if isinstance(content, list):
                        for block in content:
                            if block.get('type') == 'image_url':
                                url_data = block.get('image_url', {}).get('url', '')
                                if ',' in url_data:
                                    return url_data.split(',')[1].encode('utf-8')
                    
                    # Fallback for some models that might return a direct string or b64_json
                    elif isinstance(content, str) and 'base64' in content:
                         if ',' in content:
                             return content.split(',')[1].encode('utf-8')

                return False
        except HTTPError as e:
            error_data = e.read().decode("utf-8")
            _logger.error("OpenRouter API Error: %s", error_data)
            raise UserError(_("OpenRouter API Error: %s") % error_data)

