# -*- coding: utf-8 -*-
# Copyright (C) Softhealer Technologies Pvt. Ltd.

from odoo import fields, models, api


class SocialPost(models.Model):
    _inherit = 'social.post'

    sh_ai_generator_id = fields.Many2one('sh.ai.post.generator', string="Load from AI Generator")

    @api.onchange('sh_ai_generator_id')
    def _onchange_sh_ai_generator_id(self):
        if self.sh_ai_generator_id:
            if self.sh_ai_generator_id.sh_generated_caption:
                self.message = self.sh_ai_generator_id.sh_generated_caption
            if self.sh_ai_generator_id.sh_generated_image_ids:
                # Replace existing images with generated ones
                self.image_ids = [(6, 0, self.sh_ai_generator_id.sh_generated_image_ids.ids)]
