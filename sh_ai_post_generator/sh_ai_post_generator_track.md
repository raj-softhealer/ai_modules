# `sh_ai_post_generator` Development Track

This file securely tracks all changes requested by the user and made by the AI. Reverting or deleting prior history inside this file is prohibited. New updates should be purely appended.

## 2026-04-13: UI and Action Improvements
**Reason**: The user requested populated default prompts for ease of use, a menu link to the AI Providers, and the segregation of generation actions (Generate Both, Regenerate Image, Regenerate Text).

**Changes**:
1. Added defaults to `sh_social_caption_prompt` and `sh_social_image_prompt` fields in `/models/sh_ai_llm.py`
    *   *Old Code*: `sh_social_caption_prompt = fields.Text(string="System Prompt - Caption", ...)`
    *   *New Code*: Added `_default_caption_prompt` returning pre-written text, and added `default=_default_caption_prompt`. Did the same for `_default_image_prompt`.
2. Created a 'Generate All' button and renamed existing buttons in `/views/sh_ai_post_generator_views.xml` to match independent regen workflows.
    *   *Old Header*: Two buttons for 'Generate Text' and 'Generate Image'.
    *   *New Header*: Three buttons: `action_generate_all` (Generate Both), `action_generate_description` (Regenerate Text), `action_generate_image` (Regenerate Image).
3. Created a menu item for AI Providers in `/views/sh_ai_post_generator_views.xml`.
    *   *Old Code*: Only `menu_sh_social_tone` existed here.
    *   *New Code*: Appended `<menuitem id="menu_sh_ai_provider" name="AI Providers" parent="social.menu_social_configuration" action="sh_ai_base.action_sh_ai_llm" sequence="60"/>`.
4. Extended python logic in `/models/sh_ai_post_generator.py` to trigger both actions simultaneously on "Generate Both" click.
    *   *Old Code*: Only `action_generate_description` and `action_generate_image` existed.
    *   *New Code*: Added `def action_generate_all(self): self.ensure_one(); self.action_generate_description(); self.action_generate_image()`.

## 2026-04-13: Refactoring Default Prompts to Demo Data
**Reason**: The user asked: `can we use demo insted these two method _default_image_prompt,_default_caption_prompt`. This makes the python implementation much cleaner by utilizing Odoo's internal `ir.default` mechanism inside data XML so fields auto-populate.

**Changes**:
1. Removed the python default methods from `models/sh_ai_llm.py`.
    *   *Old Code*: `def _default_caption_prompt(self): ... def _default_image_prompt(self): ... default=_default_caption_prompt`
    *   *New Code*: The python functions were completely removed, and the `default=` attributes removed from the `sh_social_caption_prompt` and `sh_social_image_prompt` fields.
2. Migrated the default string literal values to `ir.default` data configurations in `data/sh_ai_post_generator_data.xml`.
    *   *Old Code*: Only `sh.social.tone` records existed in the file.
    *   *New Code*: Appended two `<record model="ir.default">` tags for `sh_social_caption_prompt` and `sh_social_image_prompt` using `search="[('model', '=', 'sh.ai.llm'), ('name', '=', ...)]"` and `json_value`.

## 2026-04-13: Retrospective Provider Fix & Backfill Script
**Reason**: `ir.default` handles records created entirely *after* its insertion. However, for completely existing records (e.g., standard provider demo records distributed by `sh_ai_base`, or existing databases), the prompt field was rendered blank. The user specifically required defaults securely mirrored into these existing "added" LLM models.

**Changes**:
1. Added an explicit `_init_default_social_prompts` function handler to the LLM model.
    *   *Old Code*: No script existed to write backwards to existing empty fields.
    *   *New Code*: Implemented `@api.model def _init_default_social_prompts(self):...` which searches globally for any LLM with a blank prompt and hard-writes the string.
2. Initialized the trigger event automatically upon module update.
    *   *Old Code*: File ended at `ir.default` definitions.
    *   *New Code*: Added `<function model="sh.ai.llm" name="_init_default_social_prompts"/>` below the `ir.default` records in `sh_ai_post_generator_data.xml` which executes the backfill upon installing/updating.

## 2026-04-13: Refactoring Backfill Script to Pure Demo Data
**Reason**: The user indicated `this is looking lengthy, can't we do this just by demo data not using python?`. Bypassing the backfill logic makes the python component drastically thinner while natively updating the preexisting `sh_ai_base` records via standard Odoo inheritance inside XML.

**Changes**:
1. Removed `_init_default_social_prompts` functionality completely from `/models/sh_ai_llm.py`.
    *   *Old Code*: Python method used to find empty prompts and populate them.
    *   *New Code*: Method entirely deleted. File returned to core fields only.
2. Formatted existing providers using clean inheritance inside `/data/sh_ai_post_generator_data.xml`.
    *   *Old Code*: Relied on `ir.default` and a `<function>` tag.
    *   *New Code*: Replaced the `<function>` tag with explicit `<record id="sh_ai_base.demo_gemini_3_flash_preview" model="sh.ai.llm">...` entries for each of the 5 demo LLMs provided in `sh_ai_base`, forcefully injecting the strings as requested natively without python parsing.

## 2026-04-14: Dynamic Post Types and Custom Prompt Support
**Reason**: The user requested a new flow where posts can be "Product/Service" based or "Normal" (prompt-based). Visibility of fields and buttons must adapt to the selected post type and content type.

**Changes**:
1. Added `sh_post_type` and `sh_content_type` fields to `sh.ai.post.generator`.
    *   *Old Code*: Not exist.
    *   *New Code*: Defined as selection fields.
2. Implemented custom prompt fields `sh_caption_prompt` and `sh_image_prompt`.
    *   *Old Code*: Not exist.
    *   *New Code*: Text fields visible only when `sh_post_type == 'normal'`.
3. Updated generation logic in `models/sh_ai_post_generator.py`.
    *   *Old Code*: Logic was hard-coded to use product-based templates.
    *   *New Code*: Actions detect `sh_post_type`. If 'normal', they use the custom prompts; if 'product_service', they use the product harvested data.
4. Refined view visibility and button logic in `views/sh_ai_post_generator_views.xml`.
    *   *Old Code*: Buttons were always visible (or hidden for normal posts by previous manual change).
    *   *New Code*: Buttons are visible based on `sh_content_type`. 'Generate Content' is hidden if 'only_image' is selected, and 'Generate Image' is hidden if 'only_content' is selected.
5. Made `sh_product_id` optional in Python but conditionally required in XML.
    *   *Old Code*: `required=True` at model level.
    *   *New Code*: `required=False` at model level, `required="sh_post_type == 'product_service'"` in XML.

## 2026-04-14: JPG Format, Dynamic Logos, and Reference Images
**Reason**: To optimize for web use and user flexibility, the system now generates lighter JPG images, pulls branding from the currently active company, and allows attaching reference images for precision in manual modes.

**Changes**:
1. Added `company_id` and `sh_reference_image` fields.
    *   *Old Code*: Logo was related to product's company; no reference image support.
    *   *New Code*: Added `company_id` (defaults to current) and related `sh_company_logo` to it; added `sh_reference_image` binary field.
2. Switched image output from PNG to JPEG.
    *   *Old Code*: Saved attachments as `.png` with `image/png` mimetype.
    *   *New Code*: Now saves as `.jpg` with `image/jpeg` mimetype and applies JPEG compression (95 quality) during branding.
3. Updated Branding Engine (`_apply_logo_branding`).
    *   *Old Code*: Only checked `sh_company_logo`.
    *   *New Code*: Fallbacks to `self.env.company.logo` if field is empty, and converts all output to RGB JPEG.
4. UI Improvements in `/views/sh_ai_post_generator_views.xml`.
    *   *Old Code*: No reference image field; LLM/Tone fields were direct.
    *   *New Code*: Integrated `sh_reference_image` (visible for normal image posts) and `company_id` (for multi-company support).

## 2026-04-14: Product Category Support & Prompt Enrichment
**Reason**: To provide the AI with deeper context about the items being promoted, the system now harvests the Product Category and includes it as a first-class variable in all generation prompts.

**Changes**:
1. Added `sh_product_category` related field.
    *   *Old Code*: Only Name, Price, and Description were harvested.
    *   *New Code*: Specifically pulls `categ_id.name` from the product template.
2. Implemented `{product_category}` placeholder.
    *   *Old Code*: Placeholders were limited to product basics.
    *   *New Code*: Both `action_generate_description` and `action_generate_image` now recognize and replace `{product_category}` in the system and user prompts.
3. Updated all demo records in `/data/sh_ai_post_generator_data.xml`.
    *   *Old Code*: Prompt templates only mentioned name/price/desc.
    *   *New Code*: All 5 provider demo records now include `- Category: {product_category}` in their default instructions to ensure higher quality output.
4. UI Update in `/views/sh_ai_post_generator_views.xml`.
    *   *Old Code*: Product Data group showed limited fields.
    *   *New Code*: Inserted the Category field at the top of the Product Data subgroup.

## 2026-04-14: Prompt Placeholder Safeguard (Auto-Failover)
**Reason**: To prevent "empty" AI generations if a user accidentally removes placeholders like `{product_name}` from their settings, a safeguard was added to inject fact-checked context automatically behind the scenes.

**Changes**:
1. Implemented Placeholder Presence Detection in `models/sh_ai_post_generator.py`.
    *   *Old Code*: Logic only searched and replaced; if the tag was missing, the data was lost.
    *   *New Code*: The module now checks if `{product_name}`, `{product_price}`, `{product_description}`, or `{product_category}` are present in the provider's prompt.
2. Logic for `action_generate_description` Safeguard.
    *   *Old Code*: Sent the prompt exactly as edited.
    *   *New Code*: If any critical product data placeholder is missing from the user's prompt, the system builds a hidden `context_safeguard` block and appends it to the system message automatically.
3. Logic for `action_generate_image` Safeguard.
    *   *Old Code*: Prompt string was purely dependent on replacements.
    *   *New Code*: If description or category are missing from the image prompt template, they are appended as a factual note at the end of the AI request string.
4. Failover Messaging.
    *   *New Code*: Uses a formatted note: `(Note: Use these details even if not in the main prompt: ...)` ensuring the LLM respects the data even if the user's template is poorly formatted.

## 2026-04-14: Mandatory Context Injection & Simplified Prompts
**Reason**: To maximize user ease-of-use and prevent accidental data loss, the system was refactored. The user no longer needs to manage `{product_*}` placeholders; the backend now guarantees all product facts are injected into every AI request automatically.

**Changes**:
1. Global Refactoring of `models/sh_ai_post_generator.py`.
    *   *Old Code*: Relied on manual `.replace()` for name, price, description, etc.
    *   *New Code*: Simplified `_get_description_prompt` to only handle style (Tone).
2. Implementation of Mandatory Structured Context.
    *   *New Code*: Both `action_generate_description` and `action_generate_image` now build a structured `### PRODUCT DATA ###` block in the Python code and append it to the system/user instructions automatically.
3. XML Demo Data Purification.
    *   *Old Code*: Long, redundant XML records repeating product placeholders for every provider.
    *   *New Code*: All 5 LLM provider records in `data/sh_ai_post_generator_data.xml` have been stripped of technical placeholders. They now contain clean, natural language style instructions.
4. Robustness Guarantee.
    *   *Result*: Users can now write any prompt they want without fear of "breaking" the data connection. The AI will always receive a clean list of Name, Category, Price, and Description as a formal context block.

## 2026-04-14: Total Placeholder Removal & Mandatory Tone Injection
**Reason**: To achieve a 100% natural language interface, all technical curly bracket placeholders (including `{tone_instruction}` and `{platform}`) were removed from the user-facing configuration. 

**Changes**:
1. Removal of all Substitution Logic.
    *   *Old Code*: Python logic searched for `{tone_instruction}` and other tags.
    *   *New Code*: `_get_description_prompt` now returns the exact raw text from the record. No replacement takes place.
2. Mandatory Style Injection.
    *   *New Code*: Tone instructions are now automatically harvested from the selected Tone record and injected into a new `### GENERATION PARAMETERS ###` block alongside the product facts in the backend.
3. 100% Text-Only XML Data.
    *   *New Code*: The `sh_ai_post_generator_data.xml` file is now completely free of technical symbols. Every prompt is written as a simple, human-readable sentence.
4. Image Generation Style.
    *   *New Code*: Tone/Style record instructions are now also mandatorily injected into image requests to ensure visual consistency with the text tone.

## 2026-04-14: Standard Workflow Stages (Preparation, In-Review, Finalized)
**Reason**: To give the user a clear sense of progress and to protect generated assets, a formal stage-based workflow was implemented. Records can now be prepared, reviewed, and finalized.

**Changes**:
1. Added `state` Selection Field in `models/sh_ai_post_generator.py`.
    *   *Stages*: `draft` (Preparation), `in_review` (In-Review), `finalized` (Finalized).
2. Automation of State Transitions.
    *   *New Logic*: Whenever `action_generate_description` or `action_generate_image` completes, the state automatically moves from `draft` to `in_review` to signal that results are ready for human verification.
3. Implemented State Management Actions.
    *   *New Actions*: `action_finalize` (Locks the record) and `action_set_to_draft` (Resets the record for re-edits).
4. UI Enhancements in `/views/sh_ai_post_generator_views.xml`.
    *   *Statusbar*: Integrated a standard statusbar widget visible at the top of the form.
    *   *Conditional Headers*: "Generate" buttons are hidden once a post is `finalized`. "Finalize Post" button only appears when content is ready (`in_review`).
5. Protection of Records.
    *   *Readonly Logic*: Every field (Product, Prompt, Generation Results) becomes strictly `readonly` once the state is `finalized`. This prevents accidental edits to approved social media copy.

## 2026-04-14: UI Refinements: Guided Headers & List View Badges
**Reason**: To improve visual feedback and user guidance, the stages were integrated into the list view and the header buttons were updated with smarter highlighting roles.

**Changes**:
1. Added Stage Badges to the List View.
    *   *New Code*: In `sh_ai_post_generator_view_tree`, the `state` field was added using `widget="badge"`.
    *   *Decorations*: `info` (blue) for Preparation, `warning` (orange) for In-Review, and `success` (green) for Finalized.
2. Refined Header Button Logic.
    *   *Draft Logic*: "Generate Content/Image" buttons now use `oe_highlight` only in the Preparation stage to guide initial action.
    *   *Review Logic*: "Finalize Post" now becomes the primary `oe_highlight` button only when results are ready for approval.
    *   *Hiding*: Explicitly ensured all generation buttons are removed from the header once a post is `finalized`.
3. Maintenance of Tracking Integrity.
    *   *Commit*: All structural and UI visibility logic paths are now synchronized across the module.

## 2026-04-14: Dynamic Record Naming & Automated Sequencing
**Reason**: To replace generic "New" titles with descriptive, context-aware names and ensure every record has a unique traceability reference.

**Changes**:
1. Defined `ir.sequence` in `data/sh_ai_post_generator_data.xml`.
    *   *Result*: New records are now born with a clean, sequential reference (e.g., `AI/0001`).
2. Implemented Automated Renaming Logic in `models/sh_ai_post_generator.py`.
    *   *Generation Hook*: The `action_generate_*` methods now proactively rename the record once AI data is received.
3. Descriptive Naming Patterns.
    *   *Product Posts*: The record is renamed to `Post: [Product Name]`.
    *   *Normal Posts*: The record is renamed using a **30-40 character snippet** of the user's prompt (e.g., `Post: Best practices for remote work...`).
4. Readability Safeguards.
    *   *New Logic*: Prompt snippets are stripped of newlines and truncated with "..." to ensure Breadcrumbs and List views remain clean and readable. 
5. Error Handling.
    *   *Cleanup*: Fixed broken Python try/except structures that were interfering with the naming updates.

## 2026-04-14: OpenRouter Image Model Inheritance & Automated Sync
**Reason**: To enable filtering of OpenRouter models specifically for image generation without modifying the core `sh_ai_base` module.

**Changes**:
1. Inherited `sh.ai.openrouter.model` in `sh_ai_post_generator`.
    *   *New Field*: Added `sh_is_image_model` (Boolean). This field is now available on the OpenRouter model catalog via inheritance.
2. Inherited `sh.ai.llm` to extend the Sync Logic.
    *   *Method Override*: Overrode `action_fetch_openrouter_models`.
    *   *Dual-Call Logic*: The method now calls `super()` first (to get standard tool-capable models) and then performs a **second API call** to `https://openrouter.ai/api/v1/models?output_modalities=image`.
3. Automated Tagging.
    *   Any models returned from the `output_modalities=image` endpoint are automatically created or updated with `sh_is_image_model = True`.
4. Maintenance of Modular Integrity.
    *   *Safety*: All new logic resides strictly within the `sh_ai_post_generator` module, leaving the base AI infrastructure clean and stable.
5. Registration.
    *   Updated `models/__init__.py` to include the new inheritance file.

## 2026-04-14: Image Model Selection Infrastructure & Branded Data
**Reason**: To provide users with a specialized UI for selecting image generation models, separate from text generation models, and to support both direct and aggregated (OpenRouter) providers.

**Changes**:
1. Field Upgrades.
    *   **sh.ai.llm**: Added `sh_is_image_model` (Boolean) to flag specific engine instances (like DALL-E) as image-capable.
    *   **sh.ai.post.generator**: 
        *   Added `sh_provider_type` (Selection: Direct/OpenRouter).
        *   Added `sh_direct_model_id` (Filtered Many2one to `sh.ai.llm`).
        *   Added `sh_openrouter_model_id` (Filtered Many2one to `sh.ai.openrouter.model`).
2. Professional Demo Data.
    *   Added **8 new records** to `sh.ai.llm` including OpenAI's DALL-E series and Google's latest **Imagen 4** and **Nano Banana** (Gemini 3.x) preview series.
    *   Integrated branded icons (`chatgpt.png` and `gemini.png`) and optimized system prompts for image generation.
3. UI Refinements.
    *   Redesigned the "AI Configuration" section in the form view.
    *   Implemented **Radio Selection** for Provider Type with **Conditional Visibility** for the model selection fields.
    *   Renamed `sh_llm_id` to **"Text AI Provider"** to clarify its specific role in the caption generation phase.
4. Filtering.
    *   Applied domains to all image model selection fields to ensure only records tagged with `sh_is_image_model = True` appear in the selections.

## 2026-04-15: Image Generation Logic Activation & OpenRouter Integration
**Reason**: To make the "Generate Image" button respect the user's granular model selections instead of defaulting to hardcoded fallback models.

**Changes**:
1. Refactored `action_generate_image`.
    *   *Dynamic Resolution*: Implemented logic to extract API keys and technical model codes based on whether the user picked **Direct** or **OpenRouter**.
    *   *Credential Mapping*: 
        *   Direct mode pulls keys directly from the selected `sh.ai.llm` record.
        *   OpenRouter mode pulls the key from the main "Text AI Provider" but the model from the "OpenRouter Image Model" catalog.
2. New API Support.
    *   **OpenRouter Image Gateway**: Added the `_call_openrouter_image` helper method. This enables image generation through the OpenRouter platform (compatible with the standard image generation schema).
3. Flexibility.
    *   Removed hardcoded references to DALL-E 3 and Imagen. The system now passes the exact `model_code` selected in the UI to the AI API, allowing users to immediately test new models (like Imagen 4 or Flux) without code updates.
4. Error Handling.
    *   Added specific validation checks to ensure a model and key are present for the chosen provider type before attempting the API call.

## 2026-04-15: Smart Content-Aware Visibility Logic
**Reason**: To declutter the user interface and prevent confusion by hiding AI provider configurations that are irrelevant to the current post's content type.

**Changes**:
1. Dynamic UI Refinement.
    *   **Text AI Provider**: Now automatically hides if the Content Type is set to **"Only Image"**, as no caption generation is required.
    *   **Image Model Selectors**: The entire image generation configuration (Provider Type, Model Selectors) now hides if the Content Type is set to **"Only Content"**.
2. Complex Visibility Rules.
    *   Updated the XML `invisible` attributes to combine multiple states (e.g., hiding an OpenRouter Image Model if the main provider is Direct OR if the post is Only Content).
3. Field Requirement Logic.
    *   Synchronized the `required` attributes with the visibility rules, so Odoo only enforces model selection for the generation tasks actually being performed.
4. UI Cleanup.
    *   Ensured the "Social Tone" and "Product Data" sections remain logically grouped even as upper fields toggle visibility.

## 2026-04-15: Bidirectional Domain Filtering (Text vs. Image)
**Reason**: To ensure complete functional isolation between text generation tools and image generation tools, preventing users from selecting an image engine (like DALL-E) to write a caption or a text engine to generate an image.

**Changes**:
1. Text Provider Restricted.
    *   Updated the `sh_llm_id` (Text AI Provider) field with a strict domain: `[('sh_is_image_model', '=', False)]`.
    *   Updated the default search logic for the field to also respect this image-exclusion filter.
2. Complete Structural Separation.
    *   **Captions**: Linked exclusively to non-image models.
    *   **Images**: Linked exclusively to image-tagged models (Direct or OpenRouter).
3. Improved Selection Relevance.
    *   The dropdowns for both phases (Captioning and Imaging) are now cleaner, showing only the logical candidates for the task at hand.

## 2026-04-15: UI-Level Domain Enforcement (Dropdown Fix)
**Reason**: To resolve an issue where the web client's dropdown cache or python-level domains were bypassed, causing image models to still appear in the text generation selection.

**Changes**:
1. Global XML Domain.
    *   Applied `domain="[('sh_is_image_model', '=', False)]"` directly to the `sh_llm_id` field in `sh_ai_post_generator_view_form`.
    *   Enforced the same logic for image-specific Many2one fields to maintain consistency.
2. Filter Reliability.
    *   Moving the logic to the XML layer ensures the Odoo Web Client re-evaluates the query every time the dropdown is opened, even if records are fetched from a local cache.
3. Form Integrity.
    *   Added standard model options (`no_create`, `no_open`) alongside the domain to create a locked-down, specialized selection experience.

## 2026-04-15: Gemini API V1Beta & Recommended Imagen Endpoints
**Reason**: To resolve 404 errors in Gemini image generation caused by outdated Vertex AI endpoint patterns and to comply with Google's latest model deprecation notices.

**Changes**:
1. Migration to Google AI Studio v1beta API.
    *   *New Code*: Refactored `_call_gemini_image` and `_call_gemini_chat` in `sh_ai_post_generator.py` to use `https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent`.
2. Updated Payload Structure.
    *   *New Code*: Switched to the modern `contents`/`parts` schema, supporting both text and `inlineData` (base64) for multimodal requests.
3. Adoption of Recommended Model Endpoints.
    *   *Migration*: Updated `sh_ai_post_generator_data.xml` to replace custom `imagen-4-*` codes with the official recommended placeholder: `gemini-2.5-flash-image`.

## 2026-04-15: AI Vision & Multimodal Product Context
**Reason**: To provide the AI with visual "eyes" to see the actual product being promoted, ensuring higher accuracy in both caption writing and image generation.

**Changes**:
1. Vision for Captioning.
    *   In `action_generate_description`, if a product image exists, it is now appended to the message history as a base64 part.
2. Logic for Image Reference.
    *   In `action_generate_image`, the product image (`image_1024`) and any user-uploaded Reference Images are sent to the image model to act as a visual guide.
3. Translation to Gemini Multimodal format.
    *   Added logic to `_call_gemini_chat` and `_call_gemini_image` to parse standard OpenAI-style message lists into the specific `inlineData` format required by Google.

## 2026-04-15: Diagnostic Verbose Logging & Debug Trace
**Reason**: To provide developers with a clear "black box" audit trail of what is being sent to and received from AI providers, specifically with clear visual separation.

**Changes**:
1. High-Visibility Multi-Line Logs.
    *   *New Logs*: Added `_logger.info` calls with `\n\n` and `=== HEADERS ===` to isolate blocks like `=== AI CAPTION PROMPT ===` and `=== AI CHAT RESPONSE ===`.
2. Raw JSON Response Dumps.
    *   Instrumented all helper methods (`OpenAI`, `Gemini`, `OpenRouter`) to log the full JSON body received from the API before parsing.
3. Prompt Audit.
    *   The exact prompt string (after all context injections) is now logged before transmission for instant parity verification.

## 2026-04-16: Context-Awareness & Multimodal Refinement
**Reason**: To achieve a professional, automated UI and eliminate the need for users to manage technical string placeholders.

**Changes**:
1. **Dynamic Visibility Logic**:
    *   *New Code*: Implemented "Chameleon" form behavior in `sh_ai_llm_views.xml` and `sh_ai_post_generator_views.xml`. Tone fields hide during image-only generation, and provider details toggle based on model type.
2. **"No-Bracket" Policy (Placeholder Purge)**:
    *   *Refactoring*: Removed all manual `{product_name}`, `{tone}`, etc., tags from `sh_ai_post_generator_data.xml`.
    *   *Backend Injection*: Replaced legacy `.replace()` logic in `sh_ai_post_generator.py` with structured context injection. The backend now appends formal `### PRODUCT DATA ###` and `### GENERATION PARAMETERS ###` blocks to every AI request.
3. **Reference-First Imaging**:
    *   *Logic Shift*: In `action_generate_image`, linguistic tone instructions were removed to prevent artistic artifacts. The system now prioritizes visual consistency with the actual product image and reference uploads.
4. **Data Integrity**:
    *   *Fix*: Corrected a file path typo in demo data (`sh_api_base` -> `sh_ai_base`) that was causing module upgrade failures.

## 2026-04-16: LiteLLM Integration & Token Dashboard
**Reason**: To provide users with real-time transparency into AI token usage and estimated costs for both text and image generation.

**Changes**:
1. **LiteLLM Bridge Integration**:
    *   *Dependency*: Registered `litellm` in `__manifest__.py` under `external_dependencies` and installed it via server-side pip.
    *   *Standardization*: Moved imports to the file header with a global `LITELLM_AVAILABLE` safety flag in `sh_ai_post_generator.py`.
2. **Pre-Flight Token Sentinel**:
    *   *New Fields*: Added `sh_caption_est_tokens` and `sh_image_est_tokens` using `@api.depends` logic.
    *   *Shadow Prompting*: The system now silently assembles the final prompt "in-memory" whenever the form is edited to calculate exact usage before the user clicks "Generate."
3. **Accurate Multimodal Counting**:
    *   Utilizes LiteLLM's internal tokenizers for OpenAI and a custom token buffer for Gemini vision tasks to ensure high accuracy for image payloads.
4. **Compact UI & Alignment**:
    *   *Design*: Created an "Est. Value" badge system in the AI Setup block.
    *   *Polish*: Implemented `align-items-baseline` and `line-height: 1` styles to ensure numbers and the "Tokens" label sit in a perfectly balanced row.

## 2026-04-17: Social Platform Intelligence & 14-Ratio Precision
**Reason**: To transform the generator into a professional marketing suite, the system now understands platform-specific nuances (LinkedIn vs Instagram) and provides precision aspect ratios for every placement (Stories, Banners, Fees).

**Changes**:
1. **Platform Intelligence Engine**:
    * Added `sh_social_media_ids` (M2M) to the setup.
    * Updated `action_generate_caption` to inject platform-aware directives (e.g., emojis for Instagram, bullet points for LinkedIn) into the system prompt.
2. **14-Ratio Cinematic Suite**:
    * Expanded `sh_image_size` field with 14 unique aspect ratios (21:9, 8:1, 4:5, 1:8, etc.).
    * Shifted default ratio to **4:3 (Classic)**.
    * Implemented a **Dynamic Aspect Ratio Resolver** in the logic to provide specific composition instructions to the AI based on the selected frame.
3. **API Setup UI Cleanup**:
    * Removed 'LiteLLM' and Token Estimation fields to simplify the user experience and reduce backend overhead.

## 2026-04-17: "Fast-Tag" Automation, API Guards & Record Naming
**Reason**: To eliminate manual steps and prevent configuration errors, the system now automates SEO tagging and record naming while providing a safety layer for API keys.

**Changes**:
1. **Fast-Tag Automated SEO**:
    * Implemented `_generate_hashtags_only` to generate optimized tag blocks.
    * Added a user-configurable **Hashtag Strategy Prompt** to the AI Provider model.
    * **Auto-Trigger**: Image-only generation now automatically populates the caption field with professional hashtags if it is otherwise empty.
2. **API Guard Validation**:
    * Added pre-flight check logic to all generation methods to detect empty or placeholder API keys ("Enter your...") and provide clear `UserError` messages.
3. **Unified Record Naming**:
    * Consolidated all renaming logic into a single `_update_record_name` helper.
    * Unified naming pattern: `Post: [Product Name]` or `Post: [Prompt Snippet]`.
4. **Workflow Optimization**:
    * Removed the "Generate AI" button from the standard `social.post` header to enforce a "Generator-First" workflow.

## 2026-04-17: Visual Identity Protection & Logic Decoupling
**Reason**: To achieve a clean separation of concerns, visual consistency rules were moved from hardcoded Python logic into user-configurable database prompts.

**Changes**:
1. **System Prompt Expansion**:
    * Added `sh_social_hashtag_prompt` to `sh.ai.llm` and its configuration view.
2. **"Visual Identity" Demo Data**:
    * Injected strict **Visual Consistency Guidelines** (Priority 1: Identity, Priority 2: Materials) into the demo records in `data/sh_ai_post_generator_data.xml`.
3. **Backend Logic Purification**:
    * Removed redundant hardcoded consistency lines from `sh_ai_post_generator.py`.
    * **Structural Safety Net**: Re-implemented "Hardcoded Structural Constraints" in the code to strictly forbid conversational filler (the "Chatty AI" issue), ensuring only ready-to-post content reaches the UI.
