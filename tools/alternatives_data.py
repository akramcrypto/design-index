#!/usr/bin/env python3
"""The tools that get an "alternatives" page, and what is honestly on each one.

Only tools people actually search alternatives for, and only alternatives that do
the same job for the same kind of user. Each reason says what makes it a real
substitute or where it differs - never "also a design tool".

Keys are the entry's name in the index. `slug` is the public path.
"""

ALT = {
 'Figma': {
  'slug': 'figma',
  'best_en': 'the browser-based interface tool most teams now design in, with real-time multiplayer and a large plugin and community-file library.',
  'best_ar': 'أداة تصميم الواجهات في المتصفح التي تعمل عليها معظم الفرق الآن، بتعاون فوري ومكتبة كبيرة من الإضافات وملفات المجتمع.',
  'alts': [
   ('Penpot', 'open source and self-hostable, with CSS-native components instead of a proprietary format.', 'مفتوح المصدر ويمكن استضافته بنفسك، بمكوّنات مبنية على CSS بدل صيغة مغلقة.'),
   ('Sketch', 'Mac-only and file-based; the mature choice if you work alone or your team already has years of Sketch files.', 'يعمل على ماك فقط وبملفات محلية؛ الخيار الناضج إذا كنت تعمل وحدك أو لديك ملفات Sketch قديمة.'),
   ('Framer', 'moves from design straight to a published site, which Figma cannot do without another tool.', 'ينتقل من التصميم إلى موقع منشور مباشرة، وهو ما لا يفعله فيغما دون أداة أخرى.'),
   ('Lunacy', 'free on Windows and Linux too, with built-in icons, photos and illustrations.', 'مجاني ويعمل على ويندوز ولينكس أيضًا، مع أيقونات وصور ورسوم مدمجة.'),
   ('Affinity Designer', 'a one-off purchase for vector work with no subscription, better for print and illustration than for UI systems.', 'دفعة واحدة للعمل المتجهي بدون اشتراك، أنسب للطباعة والرسم من أنظمة الواجهات.'),
   ('Canva', 'for people who need a finished graphic, not a design file: templates instead of components.', 'لمن يريد تصميمًا جاهزًا لا ملف تصميم: قوالب بدل المكوّنات.'),
   ('Adobe XD', 'still installed in agencies that never migrated; no longer developed, so treat it as maintenance only.', 'ما زال مثبتًا في وكالات لم تنتقل منه؛ لم يعد يُطوَّر، فاعتبره للصيانة فقط.'),
  ]},
 'Adobe Photoshop': {
  'slug': 'photoshop',
  'best_en': 'the reference for photo retouching and compositing, and still the format every other editor has to open.',
  'best_ar': 'المرجع في تعديل الصور والتركيب، وما زالت صيغته هي التي يجب أن يفتحها أي محرر آخر.',
  'alts': [
   ('Photopea', 'opens PSD files in a browser tab, free, with most of the same panels in the same places.', 'يفتح ملفات PSD في المتصفح مجانًا، بمعظم اللوحات نفسها في الأماكن نفسها.'),
   ('Affinity Photo', 'one payment instead of a subscription, with real raw development and 16-bit editing.', 'دفعة واحدة بدل الاشتراك، مع معالجة RAW حقيقية وتحرير 16 بت.'),
   ('GIMP', 'free and scriptable, the long-standing option on Linux; its interface takes getting used to.', 'مجاني وقابل للبرمجة، الخيار القديم على لينكس؛ واجهته تحتاج تعوّدًا.'),
   ('Pixlr', 'in the browser with no install, enough for crops, cutouts and quick colour work.', 'يعمل في المتصفح دون تثبيت، يكفي للقص والعزل وتعديل الألوان السريع.'),
   ('Krita', 'built for painting rather than retouching, with brush engines Photoshop does not have.', 'مبني للرسم لا للتصحيح، بمحركات فرشاة لا توجد في فوتوشوب.'),
   ('Capture One', 'better raw colour and tethering for studio photography, weaker at compositing.', 'أفضل في ألوان RAW والتصوير الموصول بالاستوديو، وأضعف في التركيب.'),
   ('darktable', 'free raw workflow with non-destructive editing, for photographers who do not need layers.', 'مسار RAW مجاني بتحرير غير مُتلِف، لمن لا يحتاج الطبقات.'),
  ]},
 'Adobe Illustrator': {
  'slug': 'illustrator',
  'best_en': 'the standard for vector drawing, logo construction and print-ready artwork with exact control over paths and type.',
  'best_ar': 'المعيار في الرسم المتجهي وبناء الشعارات والملفات الجاهزة للطباعة، بتحكم دقيق في المسارات والحروف.',
  'alts': [
   ('Affinity Designer', 'the closest one-off-purchase replacement, with a pixel and vector persona in one file.', 'أقرب بديل بشراء لمرة واحدة، بوضعَي بكسل ومتجه في ملف واحد.'),
   ('Inkscape', 'free and open source, strong on SVG and path effects, rougher on colour management.', 'مجاني ومفتوح المصدر، قوي في SVG ومؤثرات المسار، وأضعف في إدارة الألوان.'),
   ('CorelDRAW', 'still common in print shops and signage, with tools built for production output.', 'ما زال شائعًا في المطابع واللوحات الإعلانية، بأدوات مبنية للإنتاج.'),
   ('Vectornator: Design Software', 'free on Mac and iPad, and the fastest way to draw vectors with a pencil.', 'مجاني على ماك وآيباد، وأسرع طريقة للرسم المتجهي بالقلم.'),
   ('Figma', 'handles vector work well enough for icons and UI illustration, and keeps it in the same file as the design.', 'يتعامل مع المتجهات بما يكفي للأيقونات ورسم الواجهات، ويحفظها في نفس ملف التصميم.'),
   ('Penpot', 'open source, browser-based vector editing that exports real SVG and CSS.', 'مفتوح المصدر، تحرير متجهي في المتصفح يصدّر SVG وCSS حقيقيين.'),
  ]},
 'Canva': {
  'slug': 'canva',
  'best_en': 'fast finished graphics from templates, which is why it wins for social posts and decks rather than for design files.',
  'best_ar': 'تصاميم جاهزة بسرعة من قوالب، ولهذا يتفوق في منشورات السوشيال والعروض لا في ملفات التصميم.',
  'alts': [
   ('Adobe Express', 'the same template-first idea with Adobe fonts and stock, and a cleaner brand-kit story.', 'نفس فكرة القوالب مع خطوط ومخزون أدوبي، وإدارة هوية أنظف.'),
   ('Crello', 'now VistaCreate: templates and short video in the browser, with a generous free tier.', 'صار VistaCreate: قوالب وفيديو قصير في المتصفح، بخطة مجانية سخية.'),
   ('Kapwing', 'stronger on video than Canva, with subtitles and resizing for each platform.', 'أقوى من كانفا في الفيديو، بترجمة وتغيير مقاسات لكل منصة.'),
   ('Figma', 'when the "graphic" is really a layout that will be reused: components instead of one-off templates.', 'حين يكون "التصميم" تخطيطًا سيتكرر: مكوّنات بدل قوالب لمرة واحدة.'),
   ('Photopea', 'free pixel editing in the browser for the parts of a design a template cannot cover.', 'تحرير بكسل مجاني في المتصفح للأجزاء التي لا يغطيها القالب.'),
   ('Placeit', 'mockups and ready-made scenes rather than flat layouts.', 'موك-أب ومشاهد جاهزة بدل التخطيطات المسطحة.'),
  ]},
 'Notion': {
  'slug': 'notion',
  'best_en': 'documents, databases and light project tracking in one workspace, which is why teams use it as their wiki.',
  'best_ar': 'مستندات وقواعد بيانات وتتبع مشاريع خفيف في مساحة واحدة، ولهذا تستخدمه الفرق كويكي.',
  'alts': [
   ('Obsidian', 'local Markdown files you own, faster on large vaults, with no server in the middle.', 'ملفات Markdown محلية تملكها، أسرع في الخزائن الكبيرة، وبلا خادم وسيط.'),
   ('Coda', 'docs that behave like apps, with stronger formulas and tables than Notion.', 'مستندات تتصرف كتطبيقات، بمعادلات وجداول أقوى من نوشن.'),
   ('Craft', 'better for writing and presentation-style documents, weaker as a database.', 'أفضل في الكتابة والمستندات ذات الطابع التقديمي، وأضعف كقاعدة بيانات.'),
   ('Logseq', 'outliner and daily notes with local files and backlinks, for thinking rather than publishing.', 'مخطط ملاحظات يومية بملفات محلية وروابط خلفية، للتفكير لا للنشر.'),
   ('Roam Research', 'the original networked-notes tool; still the fastest for dense linked thinking.', 'الأداة الأصلية للملاحظات المترابطة؛ ما زالت الأسرع في التفكير المتشابك الكثيف.'),
   ('Airtable', 'when the workspace is really a database with views, not a document.', 'حين تكون المساحة قاعدة بيانات بواجهات عرض لا مستندًا.'),
   ('Evernote', 'plain notes and web clipping with no database to learn.', 'ملاحظات بسيطة وقص من الويب دون تعلّم قواعد بيانات.'),
  ]},
 'Webflow': {
  'slug': 'webflow',
  'best_en': 'design-led site building that outputs clean HTML and CSS you can hand to a developer.',
  'best_ar': 'بناء مواقع بقيادة التصميم يُخرج HTML وCSS نظيفين يمكن تسليمهما لمطوّر.',
  'alts': [
   ('Framer', 'faster for marketing sites with real motion, and publishes without a separate host.', 'أسرع لمواقع التسويق بحركة حقيقية، وينشر دون استضافة منفصلة.'),
   ('Bubble', 'when the site is really an app: accounts, data and workflows instead of pages.', 'حين يكون الموقع تطبيقًا فعلًا: حسابات وبيانات وسير عمل بدل صفحات.'),
   ('Tilda', 'block-based pages with a strong typographic default look, cheaper for small sites.', 'صفحات مبنية على بلوكات بمظهر طباعي قوي، وأرخص للمواقع الصغيرة.'),
   ('Readymag', 'made for editorial and portfolio layouts where layout control matters more than a CMS.', 'مصنوع لتخطيطات تحريرية وبورتفوليو حيث التخطيط أهم من نظام المحتوى.'),
   ('Cargo', 'the designer-portfolio option: typographic templates, minimal setup.', 'خيار بورتفوليو المصممين: قوالب طباعية وإعداد قليل.'),
   ('Squarespace', 'templates and commerce that a non-designer can run without breaking the layout.', 'قوالب وتجارة إلكترونية يستطيع غير المصمم إدارتها دون كسر التخطيط.'),
   ('Dorik', 'cheaper no-code pages with AI text, for landing pages rather than full sites.', 'صفحات أرخص بلا كود مع نصوص آلية، لصفحات الهبوط لا للمواقع الكاملة.'),
  ]},
 'After Effects': {
  'slug': 'after-effects',
  'best_en': 'the default for motion graphics and compositing, with the widest plugin ecosystem in the industry.',
  'best_ar': 'الافتراضي في موشن جرافيك والتركيب، بأوسع منظومة إضافات في المجال.',
  'alts': [
   ('Jitter', 'browser-based motion for product and UI animation, far quicker to learn for interface work.', 'حركة في المتصفح لمنتجات وواجهات، وأسرع بكثير في التعلّم لعمل الواجهات.'),
   ('Rive', 'interactive animation that runs in an app with state machines, which After Effects cannot export.', 'حركة تفاعلية تعمل داخل التطبيق بآلات حالة، وهو ما لا يصدّره أفتر إفكتس.'),
   ('Blender', 'free, and covers 3D and compositing in one program if you need more than 2D layers.', 'مجاني، ويغطي الثريدي والتركيب في برنامج واحد إذا احتجت أكثر من طبقات ثنائية.'),
   ('DaVinci Resolve', 'free version with a full Fusion compositing page and colour grading included.', 'نسخة مجانية بصفحة تركيب Fusion كاملة وتصحيح ألوان مدمج.'),
   ('Motion Array', 'not an editor but the template library that replaces hours of hand animation.', 'ليس محررًا بل مكتبة قوالب تغني عن ساعات تحريك يدوي.'),
   ('CapCut', 'for short social motion where speed matters more than layer control.', 'لحركة قصيرة للسوشيال حيث السرعة أهم من التحكم في الطبقات.'),
  ]},
 'Adobe Premiere Pro': {
  'slug': 'premiere-pro',
  'best_en': 'the standard edit bay for teams that already live in Adobe apps and exchange project files.',
  'best_ar': 'غرفة المونتاج المعتادة للفرق التي تعمل داخل تطبيقات أدوبي وتتبادل ملفات المشاريع.',
  'alts': [
   ('DaVinci Resolve', 'free for the full editor, and better colour grading than Premiere at any price.', 'مجاني للمحرر الكامل، وتصحيح ألوانه أفضل من بريمير بأي سعر.'),
   ('Final Cut Pro', 'one purchase, and much faster on Apple silicon for long timelines.', 'شراء لمرة واحدة، وأسرع بكثير على شرائح آبل في المقاطع الطويلة.'),
   ('CapCut', 'built for vertical short-form with captions and effects in two clicks.', 'مبني للفيديو العمودي القصير بترجمة ومؤثرات في نقرتين.'),
   ('Shotcut', 'free and open source, no subscription, fine for straightforward cuts.', 'مجاني ومفتوح المصدر بلا اشتراك، كافٍ للقص المباشر.'),
   ('Kdenlive', 'open source editing on Linux where Premiere does not run at all.', 'مونتاج مفتوح المصدر على لينكس حيث لا يعمل بريمير أصلًا.'),
   ('HandBrake', 'not an editor: the tool you actually need after the edit to get the file size and format right.', 'ليس محررًا: الأداة التي تحتاجها بعد المونتاج لضبط الحجم والصيغة.'),
  ]},
 'Zeplin': {
  'slug': 'zeplin',
  'best_en': 'turns a design file into specs, assets and a place developers can comment, without giving them the design file.',
  'best_ar': 'يحوّل ملف التصميم إلى قياسات وأصول ومكان يعلّق فيه المطوّرون، دون تسليمهم ملف التصميم.',
  'alts': [
   ('Figma', 'its own dev mode now covers most of what teams used Zeplin for, inside the same file.', 'وضع المطوّر فيه يغطي الآن معظم ما كان يُستخدم زبلن لأجله، داخل الملف نفسه.'),
   ('Abstract', 'version control and review for design files, which is the other half of handoff.', 'تحكم في إصدارات ملفات التصميم ومراجعتها، وهو النصف الآخر من التسليم.'),
   ('zeroheight', 'documentation for the design system rather than one-off screens.', 'توثيق نظام التصميم بدل الشاشات المنفردة.'),
   ('Supernova', 'generates documentation and code from tokens, aimed at design systems at scale.', 'يولّد توثيقًا وكودًا من الرموز، موجّه لأنظمة التصميم الكبيرة.'),
   ('Measure', 'specs and versions with a lighter setup for small teams.', 'قياسات وإصدارات بإعداد أخف للفرق الصغيرة.'),
   ('Figma Tokens', 'design tokens inside Figma, so the values developers need stay in one source.', 'رموز التصميم داخل فيغما، فتبقى القيم التي يحتاجها المطوّرون في مصدر واحد.'),
  ]},
 'Unsplash': {
  'slug': 'unsplash',
  'best_en': 'free photos that look editorial rather than stock, which is why it became the default for mockups and landing pages.',
  'best_ar': 'صور مجانية بمظهر تحريري لا "ستوك"، ولهذا صارت الافتراضي في الموك-أب وصفحات الهبوط.',
  'alts': [
   ('Pexels', 'the same free licence with more video, and a search that handles concepts better.', 'نفس الترخيص المجاني مع فيديو أكثر، وبحث يتعامل مع الأفكار بشكل أفضل.'),
   ('Pixabay', 'larger library including vectors and music, quality varies more.', 'مكتبة أكبر تشمل المتجهات والموسيقى، والجودة تتفاوت أكثر.'),
   ('Burst', 'free business and product photography with a commercial bent.', 'تصوير أعمال ومنتجات مجاني بميل تجاري.'),
   ('Kaboompics', 'each photo comes with a matching colour palette, which saves a step.', 'كل صورة تأتي مع لوحة ألوان مطابقة، وهذا يوفّر خطوة.'),
   ('Reshot', 'hand-picked free photos with an indie feel, no attribution needed.', 'صور مجانية مختارة يدويًا بروح مستقلة، دون الحاجة لذكر المصدر.'),
   ('StockSnap', 'free with a clean licence and a strong search by mood.', 'مجاني بترخيص واضح وبحث قوي حسب المزاج.'),
   ('Shutterstock', 'when you need a release, a model or a guaranteed exclusive - paid, but defensible in court.', 'حين تحتاج إفراجًا أو موديلًا أو حصرية مضمونة - مدفوع لكنه قابل للدفاع قانونًا.'),
  ]},
 'Coolors': {
  'slug': 'coolors',
  'best_en': 'the fastest palette generator in the browser, with a lock-and-shuffle flow that suits quick decisions.',
  'best_ar': 'أسرع مولّد لوحات ألوان في المتصفح، بتدفق القفل والخلط المناسب للقرارات السريعة.',
  'alts': [
   ('Color Hunt', 'curated palettes by other designers rather than generated ones.', 'لوحات مختارة من مصممين آخرين لا مولّدة آليًا.'),
   ('Adobe Color', 'harmony rules from colour theory, and it feeds straight into Adobe apps.', 'قواعد تناغم من نظرية اللون، وتتصل مباشرة بتطبيقات أدوبي.'),
   ('Huemint', 'machine-generated schemes that hold up for branding, with contrast checked.', 'توليفات آلية تصمد في الهوية البصرية، مع فحص التباين.'),
   ('Khroma', 'learns the colours you keep picking and generates from your taste.', 'يتعلم الألوان التي تختارها ويولّد من ذوقك.'),
   ('Paletton', 'precise colour-wheel maths for print and screen, less trendy than Coolors.', 'حسابات عجلة ألوان دقيقة للطباعة والشاشة، أقل عصرية من كولورز.'),
   ('Realtime Colors', 'shows the palette on a real page with real type before you commit.', 'يعرض اللوحة على صفحة حقيقية بخطوط حقيقية قبل أن تقرر.'),
   ('Radix Colors', 'accessible scales built for interfaces, not decoration.', 'سلالم ملوّنة يمكن الوصول إليها، مبنية للواجهات لا للزينة.'),
  ]},
 'Remove BG': {
  'slug': 'remove-bg',
  'best_en': 'one-click background removal that is accurate enough for product photos without any editing skill.',
  'best_ar': 'عزل الخلفية بنقرة واحدة بدقة تكفي لصور المنتجات دون أي مهارة تحرير.',
  'alts': [
   ('Photoroom', 'does the whole product-photo job: background, shadow and scene, not just the cutout.', 'يؤدي مهمة صورة المنتج كاملة: الخلفية والظل والمشهد، لا العزل فقط.'),
   ('Clipdrop', 'a set of related tools (upscale, cleanup, relight) in the same place.', 'مجموعة أدوات مرتبطة (تكبير، تنظيف، إضاءة) في المكان نفسه.'),
   ('Slazzer', 'similar cutout quality with a generous free allowance and an API.', 'جودة عزل مشابهة مع حصة مجانية سخية وواجهة برمجية.'),
   ('Pixian', 'an API-first option that is cheaper at volume than remove.bg.', 'خيار قائم على الواجهة البرمجية وأرخص عند الحجم الكبير.'),
   ('Erase.bg', 'free cutouts with no account, for occasional use.', 'عزل مجاني دون حساب، للاستخدام المتقطع.'),
   ('Cutout.pro', 'batch processing for large catalogues, plus photo cleanup.', 'معالجة دفعية للكتالوجات الكبيرة، مع تنظيف الصور.'),
   ('Unscreen', 'the same job for video rather than stills.', 'نفس المهمة لكن للفيديو لا للصور.'),
  ]},
 'Midjourney': {
  'slug': 'midjourney',
  'best_en': 'the strongest default look for stylised imagery, which is why it is still the benchmark for art direction.',
  'best_ar': 'أقوى مظهر افتراضي للصور ذات الطابع الفني، ولهذا ما زال المرجع في الإخراج البصري.',
  'alts': [
   ('Leonardo AI', 'more control over composition and a real asset pipeline for game and product art.', 'تحكم أكبر في التكوين ومسار أصول حقيقي لفنون الألعاب والمنتجات.'),
   ('Ideogram', 'the one that renders legible text inside the image, which Midjourney still struggles with.', 'الوحيد الذي يكتب نصًا مقروءًا داخل الصورة، وهو ما يعاني منه ميدجورني.'),
   ('Krea', 'real-time generation you can paint into, better for iterating on a direction.', 'توليد فوري يمكنك الرسم داخله، أفضل لتطوير اتجاه بصري.'),
   ('Adobe Firefly', 'trained on licensed material, so it is the safe choice for client work.', 'مدرَّب على مواد مرخّصة، فهو الخيار الآمن لأعمال العملاء.'),
   ('Playground', 'a canvas you can compose on rather than a prompt box.', 'لوحة تركّب عليها بدل صندوق أوامر.'),
   ('Recraft', 'outputs real vectors and brand-consistent sets, not just raster images.', 'يُخرج متجهات حقيقية ومجموعات متسقة مع الهوية، لا صور نقطية فقط.'),
   ('Stability AI', 'open models you can run locally or fine-tune on your own material.', 'نماذج مفتوحة يمكن تشغيلها محليًا أو تدريبها على موادك.'),
  ]},
 'ChatGPT': {
  'slug': 'chatgpt',
  'best_en': 'the general assistant most people start with: broad, fast and good at drafting and rewriting.',
  'best_ar': 'المساعد العام الذي يبدأ به معظم الناس: واسع وسريع وجيد في الصياغة وإعادة الكتابة.',
  'alts': [
   ('Claude', 'stronger on long documents and careful writing, with a more conservative tone.', 'أقوى في المستندات الطويلة والكتابة المتأنية، بنبرة أكثر تحفظًا.'),
   ('Gemini', 'tied into Google search and Workspace, which matters if your work lives in Docs and Gmail.', 'مرتبط ببحث جوجل وWorkspace، وهذا مهم إذا كان عملك في Docs وGmail.'),
   ('Perplexity', 'answers with sources you can check, which is the right tool for research rather than drafting.', 'يجيب بمصادر يمكن التحقق منها، وهو الأنسب للبحث لا للصياغة.'),
   ('Mistral', 'European models with open weights, for teams that cannot send data abroad.', 'نماذج أوروبية بأوزان مفتوحة، للفرق التي لا تستطيع إرسال بياناتها للخارج.'),
   ('Hugging Face', 'not a chat product but the place to run and compare open models yourself.', 'ليس منتج محادثة بل المكان لتشغيل النماذج المفتوحة ومقارنتها بنفسك.'),
   ('Ollama', 'runs models on your own machine, offline, with no data leaving the laptop.', 'يشغّل النماذج على جهازك دون اتصال، ولا تخرج أي بيانات من الحاسوب.'),
  ]},
 'ElevenLabs': {
  'slug': 'elevenlabs',
  'best_en': 'the most natural text-to-speech and voice cloning, which is why it became the default for narration.',
  'best_ar': 'أفضل تحويل نص إلى كلام واستنساخ صوت طبيعي، ولهذا صار الافتراضي في التعليق الصوتي.',
  'alts': [
   ('Murf', 'a studio-style editor around the voice, easier for corporate narration and e-learning.', 'محرر بأسلوب الاستوديو حول الصوت، أسهل للتعليق المؤسسي والتعلّم الإلكتروني.'),
   ('PlayHT', 'competitive cloning with a wider language list and a usable API.', 'استنساخ منافس بقائمة لغات أوسع وواجهة برمجية عملية.'),
   ('Resemble AI', 'built for product teams: real-time voices and deepfake detection alongside.', 'مبني لفرق المنتجات: أصوات فورية وكشف التزييق الصوتي إلى جانبه.'),
   ('Lovo', 'voice plus video editing in one place, for explainer content.', 'صوت مع تحرير فيديو في مكان واحد، للمحتوى التفسيري.'),
   ('Speechify', 'the other direction: it reads documents and web pages aloud for you.', 'الاتجاه الآخر: يقرأ المستندات وصفحات الويب بصوت عالٍ لك.'),
   ('WellSaid', 'licensed studio voices rather than clones, which clears legal review faster.', 'أصوات استوديو مرخّصة لا مستنسخة، وهذا يجيزها قانونيًا أسرع.'),
  ]},
 'Suno': {
  'slug': 'suno',
  'best_en': 'full songs with vocals from a text prompt, the closest thing to a demo studio in a browser.',
  'best_ar': 'أغانٍ كاملة بغناء من وصف نصي، أقرب شيء لاستوديو تجريبي في المتصفح.',
  'alts': [
   ('Udio', 'comparable song quality with better stem exports for editing afterwards.', 'جودة أغانٍ مقاربة مع تصدير مسارات أفضل للتحرير بعدها.'),
   ('Mubert', 'generates continuous royalty-free beds for streams and apps rather than songs.', 'يولّد خلفيات متصلة خالية من الحقوق للبث والتطبيقات لا أغاني.'),
   ('Soundraw', 'you edit the track section by section, which is what video editors actually need.', 'تعدّل المقطع قسمًا قسمًا، وهو ما يحتاجه محررو الفيديو فعلًا.'),
   ('Beatoven', 'built for background music under video, with mood and length controls.', 'مبني لموسيقى خلفية تحت الفيديو، بتحكم في المزاج والطول.'),
   ('AIVA', 'composition in a chosen style, closer to scoring than songwriting.', 'تلحين بأسلوب تختاره، أقرب للتأليف الموسيقي من كتابة الأغنية.'),
   ('Soundful', 'quick royalty-free tracks with a simpler interface than Suno.', 'مقاطع خالية من الحقوق بسرعة وبواجهة أبسط من سونو.'),
   ('Riffusion', 'generates and splits stems, useful when you want parts rather than a finished song.', 'يولّد ويفصل المسارات، مفيد حين تريد أجزاءً لا أغنية جاهزة.'),
  ]},
 'Gamma': {
  'slug': 'gamma',
  'best_en': 'a deck from a prompt in about a minute, which is why it gets used for internal presentations rather than pitch finals.',
  'best_ar': 'عرض تقديمي من وصف في دقيقة تقريبًا، ولهذا يُستخدم للعروض الداخلية لا للعروض النهائية.',
  'alts': [
   ('Beautiful.ai', 'rules keep every slide aligned as you add content, better for a long deck you will edit for weeks.', 'قواعد تحافظ على محاذاة كل شريحة أثناء الإضافة، أنسب لعرض طويل ستعدّله أسابيع.'),
   ('Pitch', 'real collaboration and versioning for teams, with a proper template system.', 'تعاون حقيقي وإدارة إصدارات للفرق، بنظام قوالب حقيقي.'),
   ('Decktopus', 'a form-driven generator: answer questions, get a deck with speaker notes.', 'مولّد يعتمد على استمارة: أجب ثم احصل على عرض بملاحظات المتحدث.'),
   ('SlidesAI', 'works inside Google Slides, so the output stays where your team already edits.', 'يعمل داخل Google Slides، فيبقى الناتج حيث يعدّل فريقك أصلًا.'),
   ('Slidesgo', 'templates rather than generation: more control, more time.', 'قوالب لا توليد: تحكم أكبر ووقت أطول.'),
   ('Slidebean', 'automates the layout of a pitch structure, with investor-deck patterns.', 'يؤتمت تخطيط هيكل العرض، بأنماط عروض المستثمرين.'),
  ]},
 'Dribbble': {
  'slug': 'dribbble',
  'best_en': 'short visual shots that show style and craft fast, which makes it the portfolio link recruiters still ask for.',
  'best_ar': 'أعمال قصيرة تُظهر الأسلوب والحِرفة بسرعة، ولهذا ما زال رابط البورتفوليو الذي يطلبه المجنّدون.',
  'alts': [
   ('Behance', 'full case studies rather than shots, which is what clients actually want to read.', 'دراسات حالة كاملة بدل لقطات، وهو ما يريد العملاء قراءته فعلًا.'),
   ('Awwwards', 'sites judged on execution, the place to be seen for web work specifically.', 'مواقع تُقيَّم على التنفيذ، والمكان المناسب للظهور في عمل الويب تحديدًا.'),
   ('Savee', 'a private-ish visual library for taste rather than a public portfolio.', 'مكتبة بصرية شبه خاصة للذوق لا بورتفوليو عام.'),
   ('Cosmos', 'clusters of imagery for finding a direction, not for being discovered.', 'تجمعات صور لإيجاد اتجاه بصري، لا ليُكتشفك أحد.'),
   ('Are.na', 'collections and connections between references, used by people who research before they design.', 'مجموعات وروابط بين المراجع، يستخدمها من يبحثون قبل أن يصمموا.'),
   ('Coroflot', 'older and quieter, but still read by hiring managers in industrial and brand design.', 'أقدم وأهدأ، لكنه ما زال يُقرأ من مسؤولي التوظيف في التصميم الصناعي والهوية.'),
  ]},
 'Mobbin': {
  'slug': 'mobbin',
  'best_en': 'a searchable library of real app screens, which is faster than hunting for examples on Dribbble.',
  'best_ar': 'مكتبة قابلة للبحث من شاشات تطبيقات حقيقية، أسرع من البحث عن أمثلة على دريبل.',
  'alts': [
   ('Page Flows', 'recorded flows rather than still screens, so you see the transition too.', 'تدفقات مسجّلة لا شاشات ثابتة، فترى الانتقال أيضًا.'),
   ('Pttrns', 'patterns organised by screen type, free and quicker for a single pattern.', 'أنماط مرتبة حسب نوع الشاشة، مجانية وأسرع لنمط واحد.'),
   ('UI Sources', 'now screensdesign: curated flows with an emphasis on mobile interaction detail.', 'صار screensdesign: تدفقات مختارة بتركيز على تفاصيل تفاعل الموبايل.'),
   ('Nicely Done', 'a smaller, more opinionated set of product patterns with notes on why they work.', 'مجموعة أصغر وأكثر انتقائية من أنماط المنتجات مع سبب نجاحها.'),
   ('Refero', 'screens from real web and app products, searchable by element.', 'شاشات من منتجات ويب وتطبيقات حقيقية، قابلة للبحث حسب العنصر.'),
   ('Screenlane', 'now part of Page Flows: the same idea with a lighter free tier.', 'صار جزءًا من Page Flows: نفس الفكرة بخطة مجانية أخف.'),
  ]},
 'Tailwind CSS': {
  'slug': 'tailwind-css',
  'best_en': 'utility classes that keep styling next to the markup, which suits component-driven front ends.',
  'best_ar': 'أصناف مساعدة تُبقي التنسيق قرب الوسم، وهذا يناسب الواجهات المبنية على مكوّنات.',
  'alts': [
   ('Bootstrap', 'ready-made components and a grid you do not have to design, faster for admin panels.', 'مكوّنات جاهزة وشبكة لا تحتاج تصميمها، أسرع للوحات الإدارة.'),
   ('Bulma', 'class-based like Tailwind but with named components, no build step required.', 'يعتمد على الأصناف كتايلويند لكن بمكوّنات مسمّاة، ودون خطوة بناء.'),
   ('DaisyUI', 'sits on top of Tailwind and gives it the component names it lacks.', 'يعمل فوق تايلويند ويمنحه أسماء المكوّنات التي تنقصه.'),
   ('Flowbite', 'Tailwind components plus interactive JavaScript behaviour out of the box.', 'مكوّنات تايلويند مع سلوك JavaScript تفاعلي جاهز.'),
   ('Preline UI', 'a larger Tailwind component set with more marketing sections.', 'مجموعة مكوّنات تايلويند أكبر بأقسام تسويقية أكثر.'),
   ('Open Props', 'design tokens as CSS variables, if you want the system without the utility classes.', 'رموز تصميم كمتغيرات CSS، إن أردت النظام دون الأصناف المساعدة.'),
  ]},
}
