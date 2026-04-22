# -*- coding: utf-8 -*-
# Copyright (C) Softhealer Technologies Pvt. Ltd.

from odoo import fields, models


class ShSocialTone(models.Model):
    _name = 'sh.social.tone'
    _description = 'Social Media Tone'
    _order = 'name'

    name = fields.Char(string="Tone Name", required=True)
    sh_prompt_instruction = fields.Text(
        string="AI Instruction", 
        required=True,
        help="Specific instructions sent to the AI to achieve this tone."
    )
