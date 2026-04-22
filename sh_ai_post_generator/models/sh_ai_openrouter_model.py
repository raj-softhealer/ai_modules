# -*- coding: utf-8 -*-
# Copyright (C) Softhealer Technologies Pvt. Ltd.

from odoo import fields, models

class ShAiOpenrouterModel(models.Model):
    _inherit = "sh.ai.openrouter.model"

    sh_is_image_model = fields.Boolean(string="Image Generation Supported", default=False)
