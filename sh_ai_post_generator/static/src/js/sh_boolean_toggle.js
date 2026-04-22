/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { BooleanToggleField } from "@web/views/fields/boolean_toggle/boolean_toggle_field";
import { _t } from "@web/core/l10n/translation";

patch(BooleanToggleField.prototype, {
    async onChange(newValue) {
        const fieldName = this.props.name;
        const record = this.props.record;
        const model = record.resModel;

        // Block Image Models from being set as Default LLM
        if (model === 'sh.ai.llm' && fieldName === 'is_default' && newValue === true) {
            const isImageModel = record.data.sh_is_image_model;
            
            if (isImageModel) {
                this.env.services.notification.add(
                    _t("An Image Model cannot be set as the Default LLM. Defaults are reserved for text-generating models."),
                    {
                        type: "warning",
                        title: _t("Selection Restricted")
                    }
                );
                
                // Revert visual state instantly
                if (this.softReload) {
                    await this.softReload();
                } else {
                    // Fallback if sh_ai_base softReload is missing/failed
                    await record.model.root.load();
                }
                return;
            }
        }

        // Proceed to parent (which includes sh_ai_base patches)
        return super.onChange(...arguments);
    },
});
