/* naqlink landing page script
   One file, no dependencies, no third-party requests.
   English lives in the HTML. This file holds the Arabic strings, the
   language switch, the operating system detection, and the release lookup
   that fills every download link from the GitHub API at runtime. */

(function () {
  "use strict";

  var REPO = "https://github.com/ahmedthebest31/naqlink";
  var RELEASES = REPO + "/releases";
  var LATEST = REPO + "/releases/latest";
  var API = "https://api.github.com/repos/ahmedthebest31/naqlink/releases/latest";
  var VIDEO = "media/naqlink-demo.mp4";
  var STORE_KEY = "naqlink.lang";

  /* The Arabic side of the page. Every key here matches a data-i18n
     attribute in index.html; a key that is missing leaves the English. */
  var AR = {
    doc_title: "naqlink — أرسل ملفًا إلى أي جهاز على شبكتك",
    doc_description: "naqlink يحوّل حاسوبًا واحدًا إلى خادم ملفات صغير على شبكتك المحلية. الهاتف أو الجهاز اللوحي أو متصفح التلفاز أو حاسوب آخر يفتح عنوانًا على الشبكة فيجد متصفح ملفات عاديًا. بلا حساب، وبلا سحابة، ولا شيء يخرج من الشبكة.",
    skip: "تجاوز إلى المحتوى",
    nav_label: "أقسام الصفحة",
    nav_features: "ما يفعله",
    nav_shots: "الصور",
    nav_security: "الأمان",
    nav_download: "التنزيل",
    lang_switch_to_ar: "تحويل الصفحة إلى العربية",
    lang_switch_to_en: "تحويل الصفحة إلى الإنجليزية",
    version_pill: "release 1.0.0",
    hero_title: "أرسل ملفًا إلى أي جهاز على شبكتك، والجهاز الآخر لا يحتاج إلى تثبيت أي شيء.",
    hero_lede: "naqlink يحوّل حاسوبًا واحدًا إلى خادم ملفات صغير على الشبكة التي هو عليها. الهاتف أو الجهاز اللوحي أو متصفح التلفاز أو حاسوب آخر يفتح عنوانًا على الشبكة فيجد متصفح ملفات عاديًا: تصفّح المجلدات، نزّل، ارفع، شغّل فيديو وارجع إليه لاحقًا. بلا حساب، وبلا سحابة، ولا شيء يخرج من الشبكة المحلية.",
    download_generic: "تنزيل",
    download_generic_sub: "لويندوز أو ماك أو لينكس",
    download_for: "تنزيل",
    download_choose: "اختر التنزيل",
    download_choose_sub: "naqlink يعمل على الحاسوب الذي فيه الملفات",
    cta_source: "المصدر على GitHub",
    cta_source_sub: "GPLv3، البرنامج كله",
    cta_note: "مجاني ومفتوح المصدر. برنامج واحد على الحاسوب الذي فيه الملفات، وكل جهاز آخر يحتاج متصفحًا فقط.",
    cta_note_mobile: "naqlink يعمل على الحاسوب الذي فيه الملفات، لا على الهاتف. اختر نظام حاسوبك من القائمة.",
    other_downloads: "تنزيلات أخرى",
    p_win_x64: "ويندوز 64 بت",
    p_win_x64_note: "installer، شغّله واتبع الخطوات",
    p_win_x64_portable: "ويندوز 64 بت، محمول",
    p_win_x64_portable_note: "installer، شغّله واتبع الخطوات",
    p_win_arm: "ويندوز على ARM",
    p_win_arm_note: "installer، شغّله واتبع الخطوات",
    p_mac_arm: "ماك، شريحة Apple",
    p_mac_arm_note: "zip فيه التطبيق، فكّه وافتحه",
    p_mac_intel: "ماك، معالج Intel",
    p_mac_intel_note: "zip فيه التطبيق، فكّه وافتحه",
    p_linux: "لينكس 64 بت",
    p_linux_note: "zip للمجلد، فكّه وشغّل الملف داخله",
    p_checksums: "checksums SHA-256",
    p_checksums_note: "لكل ملف في القائمة",
    fact_accounts: "حسابات تحتاج إلى إنشائها",
    fact_cloud: "بايت يخرج من شبكتك",
    fact_one_app: "جهاز واحد يشغّل البرنامج، وكل جهاز آخر يحتاج متصفحًا",
    why_title: "لماذا لا سحابة، ولا كابل، ولا AirDrop",
    why_intro: "كل طريقة أخرى لنقل ملف تطلب شيئًا: تطبيقًا على الطرفين، أو حسابًا، أو أن يمرّ المرور بحاسوب شخص آخر.",
    why_caption: "ما تطلبه كل طريقة لنقل ملف",
    why_col_way: "الطريقة",
    why_col_app: "تطبيق على الجهازين",
    why_col_cloud: "المرور يخرج من شبكتك",
    why_col_tv: "تعمل مع تلفاز أو جهاز لوحي قديم",
    why_row_cloud: "قرص سحابي أو تطبيق محادثة",
    why_cell_app_or_browser: "تطبيق أو متصفح",
    yes: "نعم",
    no: "لا",
    why_row_cable: "كابل أو ذاكرة USB",
    why_cell_airdrop_app: "لا، لكن جهاز Apple على كل طرف",
    why_row_lan: "أدوات مشاركة محلية بين تطبيقين",
    why_cell_both_sides: "نعم، على الطرفين",
    why_cell_sender_only: "لا، الجهاز المرسِل وحده",
    why_cell_any_browser: "نعم، أي متصفح",
    why_note: "<strong>ما لن يفعله:</strong> ليس وسيلة لنشر الملفات على الإنترنت. صُمّم لشبكة تثق بها أصلًا، عادة بيتك، وقسم الأمان يقول ذلك بوضوح.",
    how_title: "كيف يعمل",
    how_intro: "برنامج واحد على الحاسوب الذي فيه الملفات. يقدّم ذلك المجلد على الشبكة التي أنت عليها، وكل جهاز آخر يفتحه في متصفح.",
    how_step1_title: "شغّله حيث الملفات",
    how_step1_body: "على ويندوز شغّل الـ installer. على ماك ولينكس فكّ ضغط التنزيل ثم شغّل الملف الذي داخل المجلد. أول تشغيل يقول بصراحة إن المجلد الذي تختاره سيراه كل جهاز على الشبكة، ويعرض كلمة مرور هناك.",
    how_step2_title: "اختر مجلدًا واضغط بدء المشاركة",
    how_step2_body: "ذلك المجلد وكل ما داخله يصبح المشاركة. ولا شيء خارجه يمكن فتحه، أيًّا كان ما يطلبه الزائر.",
    how_step3_title: "افتح العنوان على الجهاز الآخر",
    how_step3_body: "امسح QR code بالهاتف، أو اكتب العنوان الذي تعرضه النافذة في أي متصفح على الشبكة نفسها.",
    addr_local: "العنوان الذي تكتبه. يبقى صالحًا بعد تغيّر الشبكة.",
    addr_ip: "المشاركة نفسها بعنوان IP، يظهر كلما لم يكن الاسم متاحًا.",
    features_title: "ما يفعله",
    f1_title: "لا شيء تثبّته على الطرف الآخر",
    f1_body: "أي جهاز فيه متصفح ينزّل الملفات أو يرفعها مباشرة. هاتف أندرويد، جهاز iPad، تلفاز ذكي، حاسوب آخر.",
    f2_title: "في الاتجاهين",
    f2_body: "نزّل من الحاسوب وارفع إليه، بالسحب والإفلات، مع حد للحجم وفحص للمساحة، ورفع على شكل أجزاء يستأنف ويُظهر السرعة والوقت المتبقي.",
    f3_title: "فيديو وصوت في المتصفح",
    f3_body: "صفحة تشغيل تكمل من حيث توقف جهاز آخر. ابدأ الفيديو على الحاسوب، ثم افتح الملف نفسه على التلفاز فينتظرك عند الدقيقة نفسها. ومعها قائمة Continue watching، وتحويل الترجمة من srt إلى WebVTT، ورابط تنزيل عادي للمتصفحات التي لا تستطيع تشغيل الملف.",
    f4_title: "وضع التلفاز",
    f4_body: "صفوف وأزرار أكبر، وإطارات تركيز سميكة، وحركة بمفاتيح الأسهم لريموت التلفاز. شغّله بزر وضع التلفاز أو بإضافة ‎?tv=1 إلى العنوان.",
    f5_title: "كلمة مرور إن أردت",
    f5_body: "صفحة دخول بتجزئة scrypt، وقفل لكل جهاز بعد تكرار كلمة المرور الخاطئة، وكلمة محفوظة تبقى بعد إعادة التشغيل.",
    f6_title: "روابط الضيوف",
    f6_body: "أعطِ ملفًا واحدًا أو مجلدًا واحدًا لشخص دون أن تعطيه كلمة المرور. يحمل الرابط مدة انتهاء، حتى 24 ساعة.",
    f7_title: "QR code للعنوان",
    f7_body: "امسحه بالهاتف تُفتح المشاركة. بلا كتابة عنوان IP طويل على لوحة لمس.",
    f8_title: "مجلدات لا ملفات فقط",
    f8_body: "مجلدات فرعية مع مسار تنقّل، والأحجام والتواريخ، وحذف وإعادة تسمية من المتصفح، ونقرة واحدة لتنزيل مجلد كامل كملف zip.",
    f9_title: "ترى من المتصل",
    f9_body: "كل جهاز يسمّي نفسه، وتعرض النافذة من المتصل، ويمكن فصل جهاز واحد دون أن يتأثر الباقون.",
    f10_title: "الإنجليزية والعربية",
    f10_body: "عربية فصحى حديثة بواجهة كاملة من اليمين إلى اليسار، في النافذة وفي الصفحة التي تفتحها الأجهزة الأخرى. ومظهر داكن وفاتح أيضًا.",
    f11_title: "مبني لقارئات الشاشة",
    f11_body: "كل عنصر تحكم له تسمية مرتبطة به، وتغيّرات الحالة تُعلن كنص، ولا شيء يعتمد على رؤية مكانه.",
    f12_title: "الأمان مفعّل أصلًا",
    f12_body: "ملف تعريف جلسة ورمز CSRF على كل تغيير، وإخفاء الملفات التي تبدأ بنقطة، والمستندات تُنزَّل بدل أن تُعرض، وبلا بصمة للخادم، وHTTPS اختياري.",
    f13_title: "تحديثات تتحقق من نفسها",
    f13_body: "على ويندوز يُنزَّل الـ installer، ويُقارن بـ checksum SHA-256 المنشور مع الـ release نفسه، ثم يعمل. والملف الذي لا يطابق يُحذف ولا يعمل أبدًا.",
    f14_title: "بعيدًا في شريط النظام",
    f14_body: "إغلاق النافذة يبقي المشاركة تعمل. ابدأ مصغّرًا، وابدأ مع النظام، وأوقف المشاركة تلقائيًا بعد فترة خمول.",
    f15_title: "حد للرفع",
    f15_body: "حدّد حجم الرفع من 1 ميغابايت إلى 100 غيغابايت. والحجم يُفحص أثناء كتابة الملف، لا من كلام المتصفح وحده.",
    f16_title: "كود واحد، ثلاثة أنظمة",
    f16_body: "ويندوز 64 بت وARM64، وماك على شرائح Apple وIntel، ولينكس. تُبنى وتُختبر كلها من المصدر نفسه.",
    shots_title: "الصور",
    shots_intro: "النافذة على الجهاز الذي يشارك المجلد، والمجلد نفسه مفتوحًا في متصفح هاتف.",
    alt_window: "نافذة naqlink: حقل المجلد مضبوط على ‎/tmp/share مع زر اختيار مجلد، وزرّا بدء الخادم وإيقافه، وسطر الحالة يعمل على ‎http://172.20.156.6:8000، وحقل عنوان مع زرّي النسخ والفتح في المتصفح وQR code بجانبه، وملاحظة أن اسم ‎.local متوقف، ومربّعا السماح بالرفع واستخدام كلمة مرور، وسجل نشاط يقرأ بدء الخادم على port 8000 ثم بدأ الخادم بنجاح.",
    cap_window: "النافذة على الجهاز الذي يشارك المجلد: المجلد الذي يقدّمه، والعنوان الذي يكتبه جهاز آخر، ورمزه بجانبه.",
    alt_phone: "قائمة naqlink على هاتف بعرض 390 بكسل: شارة متصل، وزر وضع التلفاز وزر المظهر في الأعلى، وبطاقة رفع ملف، ثم خمس بطاقات ملفات هي Brand assets وDesign brief.pdf وLaunch checklist.md وProduct demo.mp4 وTeam offsite.jpg، ولكل منها حجمها وتاريخها.",
    cap_phone: "المجلد نفسه في متصفح هاتف، حيث يصبح كل ملف بطاقة تحمل اسمه وحجمه وتاريخه وأزراره.",
    alt_player: "صفحة تشغيل Product demo.mp4: الفيديو يعمل عند 0:09 من 0:42، مع زر العودة إلى الملفات في الأعلى، ثم تنزيل الملف بدلًا من التشغيل وفتح الملف الأصلي.",
    cap_player: "فيديو يعمل في المتصفح، مع طريق العودة إلى المجلد وطريق تنزيل الملف بدلًا من التشغيل.",
    alt_continue: "بطاقة متابعة المشاهدة فوق مربع الرفع، تحمل اسم Product demo.mp4 وتقرأ شوهد 12%.",
    cap_continue: "فيديو بدأته على جهاز ينتظر في أعلى الصفحة على الجهاز التالي، عند الدقيقة التي توقفت عندها.",
    video_title: "عرض توضيحي",
    video_intro: "من نافذة واحدة إلى متصفح هاتف، بلقطة واحدة.",
    video_fallback: "متصفحك لا يستطيع تشغيل هذا الفيديو. وهو موجود أيضًا في صفحة releases.",
    security_title: "ما يحمي المشاركة وما لا يحميها",
    security_intro: "بصراحة، لأن الحد الصادق أهم من قائمة المزايا.",
    sec_1: "<strong>لا شيء يخرج من شبكتك.</strong> الخادم يستمع على جهازك أنت، والطريق الوحيد إليه عنوان على الشبكة المحلية. لا وسيط، ولا خدمة سحابية، ولا حساب تسجّل الدخول إليه.",
    sec_2: "<strong>بلا كلمة مرور، يستطيع كل جهاز على الشبكة فتح المشاركة.</strong> هذا هو الافتراضي، وأول تشغيل يقول ذلك بصراحة قبل أن يُشارك أي شيء.",
    sec_3: "<strong>كل مسار يُفحص.</strong> طلب الزائر يُحلّ ويُقارن بالمجلد المشارك، فـ<code dir='ltr'>..</code> والرابط الذي يشير إلى خارجه يُرفضان بدل أن يُتبعا.",
    sec_4: "<strong>كل تغيير يحتاج الجلسة.</strong> بعد ضبط كلمة مرور، يجب أن تأتي عمليات الرفع والحذف وإعادة التسمية وروابط الضيوف من جلسة مسجّلة الدخول وتحمل رمز CSRF الخاص بها، فلا تستطيع صفحة على موقع آخر أن تجعل متصفحك يفعل شيئًا هنا. وكلمات المرور الخاطئة تُعدّ لكل جهاز ويُقفل عليه مدة، تطول في كل مرة.",
    sec_5: "<strong>الملف الناقص لا يظهر مكتملًا.</strong> يُكتب المرفوع في ملف مؤقت داخل المشاركة، ولا يُنقل إلى مكانه إلا بعد اكتماله.",
    sec_6: "<strong>كلمة المرور تجزئة scrypt.</strong> والملح والتكلفة يسافران معها، فلا يمكن قراءة الملف لاستعادة كلمة المرور.",
    sec_7: "<strong>HTTPS متوقف افتراضيًا.</strong> المرور على شبكة البيت يكون HTTP عاديًا حتى تشغّله. والشهادة التي يستخدمها بعد ذلك موقّعة ذاتيًا، فتنبّه المتصفح مرة واحدة، ولا تثبت شيئًا لمن لم يُطلب منه توقّعها.",
    sec_8: "<strong>لا حسابات ولا صلاحيات لكل ملف.</strong> كلمة مرور واحدة لكل من يُسمح له بالدخول، ولا شيء يمنع الزائر من تنزيل كل ما يراه.",
    sec_9: "<strong>اسم ‎.local تسهيل، لا حماية.</strong> موجود ليكون العنوان سهل الكتابة.",
    security_limit: "<strong>الحد الصادق:</strong> صُنع naqlink لمشاركة مجلد مع أشخاص على شبكة تثق بها أصلًا، عادة بيتك. ليس وسيلة لنشر الملفات على الإنترنت، وكلمة المرور موجودة لتمنع الجار، لا مهاجمًا يملك شبكتك بالفعل.",
    settings_title: "الإعدادات",
    settings_intro: "كل ما يتذكره البرنامج يعيش في الإعدادات، في خمسة تبويبات. والـ port وعنوان الاستماع بجانب المجلد، لأنهما يحددان العنوان الذي تكتبه الأجهزة الأخرى.",
    settings_caption: "كل إعداد، وقيمته الافتراضية، وما يفعله",
    settings_col_tab: "التبويب",
    settings_col_setting: "الإعداد",
    settings_col_default: "الافتراضي",
    settings_col_what: "ما يفعله",
    tab_sharing: "المشاركة",
    tab_security: "الأمان",
    tab_network: "الشبكة",
    tab_appearance: "المظهر",
    tab_behaviour: "السلوك",
    set_folder: "المجلد",
    set_none: "لا شيء",
    set_folder_what: "المجلد الوحيد الذي تعرضه المشاركة، وكل ما داخله. ولا شيء خارجه يمكن فتحه، أيًّا كان ما يطلبه الزائر.",
    set_port: "port",
    set_port_what: "الرقم في العنوان ‎http://192.168.1.20:8000. إن كان برنامج آخر يشغله، تعرض النافذة أول port حر وتتذكر الجواب.",
    set_listen: "الاستماع على",
    set_listen_default: "جميع واجهات الشبكة",
    set_listen_what: "كلها، أو هذا الجهاز فقط، وهو مفيد لتجربة المشاركة على الجهاز نفسه.",
    set_uploads: "السماح برفع الملفات",
    set_off: "متوقف",
    set_uploads_what: "يتيح للزوار إرسال ملفات إليك، فتهبط في المجلد المشارك.",
    set_rename: "إضافة اسم الجهاز إلى الملفات المرفوعة",
    set_rename_what: "يضيف اسم الجهاز المرسِل إلى كل ملف مرفوع، فلا يستبدل هاتفان ملف photo.jpg أحدهما بالآخر.",
    set_cap: "تحديد حجم الملف المرفوع",
    set_cap_default: "مفعّل، 2048 ميغابايت",
    set_cap_what: "يرفض ما هو أكبر، بين 1 ميغابايت و100 غيغابايت. والحجم يُفحص أثناء كتابة الملف، لا من كلام المتصفح وحده.",
    set_delete: "السماح للزوار بالحذف وإعادة التسمية",
    set_on: "مفعّل",
    set_delete_what: "يعرض زرّي الحذف وإعادة التسمية في المتصفح.",
    set_hidden: "إظهار الملفات المخفية",
    set_hidden_what: "الملفات والمجلدات التي يبدأ اسمها بنقطة تبقى خارج القائمة.",
    set_password: "استخدام كلمة مرور",
    set_password_what: "ما دام متوقفًا، يستطيع أي جهاز على الشبكة فتح المشاركة. وكلمة المرور تُخزَّن كتجزئة scrypt فقط.",
    set_https: "استخدام HTTPS",
    set_https_what: "يقدّم المشاركة عبر HTTPS بشهادة موقّعة ذاتيًا. وتنبّه المتصفحات مرة واحدة بشأن الشهادة.",
    set_idle: "إيقاف المشاركة بعد",
    set_idle_default: "30 دقيقة",
    set_idle_what: "يوقف الخادم حين لا يطلب أحد شيئًا لتلك المدة. ويمكن ضبطه على «أبدًا».",
    set_mdns: "نشر اسم ‎.local",
    set_mdns_what: "يمنح المشاركة اسمًا مثل naqlink-a1b2c3.local يبقى صالحًا بعد تغيّر الشبكة. وحين لا يكون الاسم متاحًا تعرض النافذة عنوان IP بدلًا منه.",
    set_devices: "الأجهزة المتصلة",
    set_devices_what: "الأجهزة التي فتحت المشاركة، ولكل منها زر فصل، وزر السماح مجددًا لإعادة أحدها.",
    set_language: "اللغة",
    set_language_default: "الإنجليزية",
    set_language_what: "الإنجليزية أو العربية. والعربية تحوّل الواجهة كلها إلى اليمين إلى اليسار.",
    set_theme: "المظهر",
    set_theme_default: "داكن",
    set_theme_what: "داكن أو فاتح، للنافذة وللصفحة التي تفتحها الأجهزة الأخرى.",
    set_minimised: "البدء مصغّرًا في شريط النظام",
    set_minimised_what: "يفتح بلا إظهار النافذة.",
    set_autostart: "البدء عند تسجيل الدخول",
    set_autostart_what: "مدخل في سجل ويندوز أو ملف بدء تلقائي في لينكس. وماك غير مدعوم والزر يقول ذلك.",
    set_autostart_share: "بدء المشاركة فور فتح النافذة",
    set_autostart_share_what: "يشغّل الخادم عند الإقلاع بدل انتظار الزر.",
    set_tray: "إبقاء المشاركة في شريط النظام عند إغلاق النافذة",
    set_tray_what: "إغلاق النافذة يبقي المشاركة تعمل. وأيقونة الشريط توقفها أو تعيد فتح النافذة أو تُغلق البرنامج.",
    guest_title: "روابط الضيوف",
    guest_body: "رابط الضيف يعطي ملفًا واحدًا أو مجلدًا واحدًا لشخص دون أن تعطيه كلمة المرور. افتح قائمة الصف في المتصفح، واختر رابط الضيف، وحدّد كم دقيقة يعمل، وتعرض صفحة المشاركة عنوانًا ترسله. وكل من يفتح ذلك العنوان يصل إلى ذلك العنصر وحده حتى ينتهي، وأطول مدة 24 ساعة. والروابط محفوظة في الذاكرة، فإيقاف المشاركة أو إغلاق البرنامج يلغيها كلها.",
    idle_title: "مهلة الخمول",
    idle_body: "توقف المشاركة نفسها حين لا يطلب منها أحد شيئًا للمدة المضبوطة في الإعدادات، 30 دقيقة افتراضيًا، فلا تبقى مفتوحة على الشبكة بعد أن يذهب الجميع. وأي طلب يُحتسب: تصفّح مجلد، أو تنزيل ملف، أو فيديو يُبثّ، أو فتح رابط ضيف. اجعلها «أبدًا» لتبقى المشاركة تعمل حتى توقفها بنفسك. والنافذة تبقى مفتوحة ويمكن بدء المشاركة منها مرة أخرى.",
    cli_title: "سطر الأوامر، وأين تُحفظ الإعدادات",
    cli_caption: "الخيارات التي يقبلها البرنامج",
    cli_col_flag: "الخيار",
    cli_col_what: "ما يفعله",
    cli_minimized: "ابدأ في شريط النظام بلا فتح النافذة.",
    cli_smoke: "افتح النافذة، واطبع smoke-test: window shown ثم اخرج، لتُفحص نسخة على جهاز نظيف.",
    config_intro: "الإعدادات في config.json داخل مجلد بيانات التطبيق: %LOCALAPPDATA%\\naqlink على ويندوز، ومجلد البرنامج نفسه عند التشغيل من المصدر. ينشئه البرنامج في أول تشغيل، وليس جزءًا من المستودع، لأنه يحمل مجلدك وإعداداتك وتجزئة كلمة مرورك. وملف activity.log بجانبه يحفظ ما تعرضه النافذة، ويُدوَّر عند نصف ميغابايت.",
    config_reset: "احذف <code dir='ltr'>config.json</code> لتعود إلى الافتراضيات، ويُنسى المجلد وكلمة المرور معه.",
    req_title: "قبل التشغيل",
    mac_title: "على ماك",
    mac_body: "نسخ ماك غير موقّعة، فينبّه ماك أول مرة. أزل علامة الحجر الصحي قبل تشغيله:",
    linux_title: "على لينكس",
    linux_body: "نسخة لينكس تُبنى على أوبونتو 22.04، فتعمل على أي توزيعة فيها glibc 2.35 أو أحدث: أوبونتو 22.04 وأحدث، ودبيان 12 وأحدث، وفيدورا 36 وأحدث، ومشتقاتها.",
    linux_libs: "يحتاج Qt إلى مكتبات نظام قليلة غير مثبّتة على صورة سطح مكتب أو خادم مصغّرة. على دبيان وأوبونتو:",
    linux_libs_fedora: "على فيدورا وRHEL:",
    linux_note: "بلا <code dir='ltr'>libxcb-cursor0</code> (في Qt 6.5 وأحدث) لا تظهر النافذة أبدًا ويطبع Qt: <code dir='ltr'>Could not load the Qt platform plugin \"xcb\"</code>.",
    updates_title: "التحديثات",
    updates_body: "يتحقق naqlink من التحديثات عند الإقلاع، ويمكن تجاهل release أو تأجيل التذكير. على ويندوز، حين يتوفر release جديد، يُنزَّل الـ installer، ويُقارن بـ checksum SHA-256 المنشور مع الـ release نفسه، ثم يعمل بصمت ويعيد تشغيل البرنامج. وإن لم يطابق التنزيل، أو لم ينشر الـ release checksum، يُحذف الملف ولا يعمل أبدًا، وتعرض النافذة صفحة الـ release لتنزّله بنفسك. وعلى ماك ولينكس لا يوجد تحديث من داخل البرنامج، نزّل أحدث release من صفحة releases.",
    updates_limits: "يرفض المحدِّث أي رابط تنزيل ليس HTTPS على مضيف releases تابع لـ GitHub، ويتجاهل release ليس أحدث من الذي تشغّله، ويتعامل مع البيان المنشور كمدخل غير موثوق. ولا يستطيع حمايتك من الاستيلاء على المستودع نفسه، لأن البيان والبصمة يأتيان من المكان نفسه.",
    get_title: "نزّل naqlink",
    get_body: "تنزيل واحد للحاسوب الذي فيه الملفات. وكل جهاز آخر على الشبكة يحتاج العنوان فقط.",
    get_all: "كل الـ releases",
    get_all_sub: "بما فيها الأقدم",
    get_note: "كل release ينشر checksums SHA-256 لكل ملف، لتتحقق مما نزّلته.",
    footer_credit: "من صنع أحمد سامي (@ahmedthebest31)",
    footer_license: "رخصة جنو العمومية العامة، الإصدار 3.0",
    status_checking: "جارٍ قراءة أحدث release من GitHub…",
    status_failed: "لم يمكن الوصول إلى GitHub، لذا تفتح هذه الأزرار صفحة releases.",
    status_latest: "أحدث release: ",
    missing_note: "ليس في هذا الـ release بعد",
    linux_folder: "<strong>الملف التنفيذي يحتاج الملفات التي بجانبه.</strong> إصدارا لينكس وماك مجلد داخل zip، لا ملف واحد مكتفٍ بذاته: فكّ الـ zip، وأبقِ المجلد كاملًا، وشغّل البرنامج الذي داخله. على ماك افتح <code dir='ltr'>naqlink.app</code>. ولا تنقل الملف التنفيذي وحده خارج المجلد.",
    dl_caption: "كل ملف في الـ release، ولمن هو",
    dl_col_file: "الملف",
    dl_col_what: "ما هو",
    dl_win_x64: "installer لويندوز 64 بت، يُثبَّت للمستخدم وحده، في %LOCALAPPDATA%\\naqlink. وهو الخيار المعتاد على ويندوز.",
    dl_win_arm: "الـ installer نفسه لويندوز على ARM.",
    dl_win_x64_portable: "البرنامج نفسه بلا تثبيت. فكّ الـ zip في أي مكان وشغّل naqlink.exe. بلا محدِّث، فتحديثه تنزيل جديد.",
    dl_win_arm_portable: "إصدار portable لويندوز على ARM.",
    dl_linux: "مجلد يحوي الملف التنفيذي naqlink والملفات التي يحتاجها. فكّ الـ zip وشغّل البرنامج الذي داخله.",
    dl_mac_arm: "naqlink.app لأجهزة ماك بشريحة M.",
    dl_mac_intel: "naqlink.app لأجهزة ماك بمعالج Intel.",
    dl_checksums: "checksums بصيغة SHA-256 للتحقق من الملف الذي نزّلته مقابل ما نُشر.",
    dl_choose: "<strong>على ويندوز الـ installer هو الخيار المعتاد.</strong> يثبّت للمستخدم ويُبقي المحدِّث يعمل. وzip الـ portable لمنفذ لا تستطيع التثبيت عليه أو لذاكرة USB تحملها معك: البناء نفسه بلا installer وبلا محدِّث.",
    dl_unzip: "<strong>لينكس وماك يأتيان كمجلد داخل zip، لا كملف واحد.</strong> فكّ الـ zip، وأبقِ المجلد كاملًا، وشغّل البرنامج الذي داخله. الملف التنفيذي يحتاج المكتبات التي بجانبه، فلا تنقله وحده.",
    tech_title: "بماذا بُني",
    tech_intro: "كود Python واحد، يُحزَّم لكل نظام، فيتصرّف البرنامج بالطريقة نفسها في كل مكان.",
    tech_python: "<strong>Python 3.14</strong>: اللغة التي كُتب بها البرنامج كله.",
    tech_pyside: "<strong>PySide6</strong>: نافذة سطح المكتب.",
    tech_flask: "<strong>Flask</strong>: خادم الويب الذي يقدّم المشاركة.",
    tech_crypto: "<strong>cryptography</strong>: الشهادة الموقّعة ذاتيًا حين يعمل HTTPS.",
    tech_zeroconf: "<strong>zeroconf</strong>: اختياري، لاسم <code dir='ltr'>.local</code> وحده.",
    tech_packaging: "<strong>uv وPyInstaller وInno Setup</strong>: الاعتماديات، والملفات التنفيذية المستقلة، وinstaller ويندوز.",
    status_title: "أين يقف الآن",
    status_ci: "مجموعة الاختبارات تعمل على <strong>لينكس وويندوز</strong> في CI مع كل push، ولا تُقبل أي تغيير حتى تنجح المهمتان.",
    status_builds: "يُبنى من كود واحد لويندوز (x64 وARM64)، وماك (Apple Silicon وIntel)، ولينكس. وكل بناء لويندوز يُختبر اختبارًا سريعًا على جهاز نظيف قبل تحزيمه.",
    status_version: "يرفض سير عمل الـ release البناء حين تختلف النسخة في الوسم و<code dir='ltr'>pyproject.toml</code> و<code dir='ltr'>naqlink_build.iss</code> و<code dir='ltr'>version.json</code>.",
    contrib_title: "للمساهمين",
    contrib_intro: "الكود والاختبارات وسير عمل الـ release في المستودع: <a href=\"https://github.com/ahmedthebest31/naqlink\">github.com/ahmedthebest31/naqlink</a>. وREADME هناك يحمل التفاصيل، فلا تعيد هذه الصفحة كتابتها.",
    contrib_dev: "<strong>البناء والاختبار.</strong> <code dir='ltr'>uv sync --group dev --extra mdns</code>، ثم <code dir='ltr'>uv run ruff check .</code> و<code dir='ltr'>uv run pytest -q</code>. وتغطي المجموعة الخادم وطبقة التخزين وأدوات الأمان والقوالب والإعدادات والنافذة والحوارات، مع اختبار النافذة بلا شاشة.",
    contrib_release: "<strong>إصدار release.</strong> النسخة تعيش في الوسم و<code dir='ltr'>pyproject.toml</code> و<code dir='ltr'>naqlink_build.iss</code> و<code dir='ltr'>version.json</code>، ويرفض سير العمل البناء حين تختلف. ونشر الـ release يبني كل الأنظمة، ويختبر بناءات ويندوز اختبارًا سريعًا، ويرفع كل شيء مع checksums، ويكتب بيان التحديث إلى main. <a href=\"https://github.com/ahmedthebest31/naqlink#-releasing\">الخطوات في README</a>.",
    contrib_license: "<strong>الرخصة.</strong> GNU General Public License v3.0. انسخه وعدّله وأبلغ عن المشكلات: <a href=\"https://github.com/ahmedthebest31/naqlink/blob/main/LICENSE\">LICENSE</a>.",
    f17_title: "مظهر داكن وفاتح",
    f17_body: "بدّل بين الداكن والفاتح من القائمة أو من حوار الإعدادات، للنافذة وللصفحة التي تفتحها الأجهزة الأخرى.",
    f18_title: "عنوان لا يتغير",
    f18_body: "اسم .local اختياري مثل naqlink-a1b2c3.local يبقى صالحًا بعد تغيّر الشبكة. وحين لا يكون الاسم متاحًا تعرض النافذة عنوان IP بدلًا منه."
  };

  var EN = {
    status_checking: "Reading the latest release from GitHub…",
    status_failed: "GitHub could not be reached, so these buttons open the releases page.",
    status_latest: "Latest release: ",
    missing_note: "Not in this release yet",
    cta_note_mobile: "naqlink runs on the computer that holds the files, not on a phone. Pick your computer's system from the list.",
    download_for: "Download for",
    download_choose: "Choose your download",
    download_choose_sub: "naqlink runs on the computer that holds the files",
    lang_switch_to_ar: "Switch the page to Arabic",
    lang_switch_to_en: "Switch the page to English"
  };

  /* Which asset name belongs to which system, and what to call it. */
  var SYSTEMS = {
    "win-x64": {
      label: "Windows 64-bit",
      asset: "naqlink-windows-x64-setup.exe",
      note: "Installer, run it and follow the steps"
    },
    "win-arm64": {
      label: "Windows on ARM",
      asset: "naqlink-windows-arm64-setup.exe",
      note: "Installer, run it and follow the steps"
    },
    "mac-arm": {
      label: "macOS, Apple Silicon",
      asset: "naqlink-mac-apple-silicon.zip",
      note: "Zip with the app inside, unzip and open it"
    },
    "mac-intel": {
      label: "macOS, Intel",
      asset: "naqlink-mac-intel.zip",
      note: "Zip with the app inside, unzip and open it"
    },
    "linux-x64": {
      label: "Linux 64-bit",
      asset: "naqlink-linux-x64.zip",
      note: "Zip of the folder, unzip and run the file inside"
    }
  };

  var CHECKSUMS = {
    "win-x64": "checksums-windows-x64.txt",
    "win-arm64": "checksums-windows-arm64.txt",
    "mac-arm": "checksums-macos-apple-silicon.txt",
    "mac-intel": "checksums-macos-intel.txt",
    "linux-x64": "checksums-linux.txt"
  };

  /* Asset names change between builds, so match on the platform and the
     architecture in the file name instead of one exact string. Each entry is a
     list of token groups; every group has to match somewhere in the name. */
  var SYSTEM_TOKENS = {
    "win-x64": [["windows", "win"], ["x64", "amd64"]],
    "win-arm64": [["windows", "win"], ["arm64", "aarch64"]],
    "mac-arm": [["mac"], ["apple", "arm64", "aarch64", "silicon"]],
    "mac-intel": [["mac"], ["intel", "x86_64", "amd64"]],
    "linux-x64": [["linux"], ["x64", "amd64", "x86_64"]]
  };

  var PACKAGE_EXT = /\.(zip|exe|dmg|tar\.gz|tgz)$/i;

  function findForSystem(system, prefer) {
    var groups = SYSTEM_TOKENS[system];
    if (!groups || !state.release || !state.release.assets) {
      return null;
    }
    var best = null;
    each(state.release.assets, function (asset) {
      var name = String(asset.name || "").toLowerCase();
      if (name.indexOf("checksums") === 0 || !PACKAGE_EXT.test(name)) {
        return;
      }
      if (system === "mac-arm" && name.indexOf("intel") > -1) {
        return;
      }
      if (system === "mac-intel" && (name.indexOf("silicon") > -1 || /arm/.test(name))) {
        return;
      }
      if ((system === "win-x64" || system === "linux-x64") && /arm/.test(name)) {
        return;
      }
      for (var g = 0; g < groups.length; g += 1) {
        var hit = false;
        for (var k = 0; k < groups[g].length; k += 1) {
          if (name.indexOf(groups[g][k]) > -1) {
            hit = true;
            break;
          }
        }
        if (!hit) {
          return;
        }
      }
      /* Windows ships installers, macOS and Linux ship a zip of the folder.
         A card that names the portable build asks for the zip instead. */
      var wantsInstaller = prefer === "installer" ||
        (prefer == null && (system === "win-x64" || system === "win-arm64"));
      var rank = 1;
      if (/\.exe$/i.test(name)) {
        rank = wantsInstaller ? 3 : 1;
      } else if (/zip|dmg|tar\.gz|tgz$/.test(name)) {
        rank = wantsInstaller ? 1 : 3;
      }
      if (!best || rank > best.rank) {
        best = { asset: asset, rank: rank };
      }
    });
    return best ? best.asset : null;
  }

  var SYS_KEYS = {
    "win-x64": { name: "p_win_x64", note: "p_win_x64_note" },
    "win-arm64": { name: "p_win_arm", note: "p_win_arm_note" },
    "mac-arm": { name: "p_mac_arm", note: "p_mac_arm_note" },
    "mac-intel": { name: "p_mac_intel", note: "p_mac_intel_note" },
    "linux-x64": { name: "p_linux", note: "p_linux_note" }
  };

  var state = {
    lang: "en",
    system: null,
    mobile: false,
    version: null,
    release: null,
    status: { mode: "idle", tag: "" }
  };

  var textNodes = [];
  var htmlNodes = [];
  var attrNodes = [];

  function each(list, fn) {
    for (var i = 0; i < list.length; i += 1) {
      fn(list[i]);
    }
  }

  function t(key) {
    if (state.lang === "ar" && AR[key] != null) {
      return AR[key];
    }
    if (EN[key] != null) {
      return EN[key];
    }
    return null;
  }

  /* ---------- the static text, in both directions ---------- */

  function collect() {
    each(document.querySelectorAll("[data-i18n]"), function (node) {
      textNodes.push({ node: node, key: node.getAttribute("data-i18n"), en: node.textContent });
    });
    each(document.querySelectorAll("[data-i18n-html]"), function (node) {
      htmlNodes.push({ node: node, key: node.getAttribute("data-i18n-html"), en: node.innerHTML });
    });
    each(document.querySelectorAll("[data-i18n-attr]"), function (node) {
      each(node.getAttribute("data-i18n-attr").split(","), function (pair) {
        var bits = pair.split(":");
        if (bits.length !== 2) {
          return;
        }
        var attr = bits[0].replace(/^\s+|\s+$/g, "");
        var key = bits[1].replace(/^\s+|\s+$/g, "");
        attrNodes.push({ node: node, attr: attr, key: key, en: node.getAttribute(attr) || "" });
      });
    });
  }

  function applyText() {
    each(textNodes, function (item) {
      var value = state.lang === "ar" ? AR[item.key] : null;
      item.node.textContent = value != null ? value : item.en;
    });
    each(htmlNodes, function (item) {
      var value = state.lang === "ar" ? AR[item.key] : null;
      item.node.innerHTML = value != null ? value : item.en;
    });
    each(attrNodes, function (item) {
      var value = state.lang === "ar" ? AR[item.key] : null;
      item.node.setAttribute(item.attr, value != null ? value : item.en);
    });
  }

  function applyDocumentLanguage() {
    var ar = state.lang === "ar";
    document.documentElement.lang = ar ? "ar" : "en";
    document.documentElement.dir = ar ? "rtl" : "ltr";
    document.title = ar ? AR.doc_title : document.documentElement.getAttribute("data-en-title");
    var description = document.querySelector('meta[name="description"]');
    if (description) {
      description.setAttribute("content", ar ? AR.doc_description : description.getAttribute("data-en-content"));
    }
    var toggle = document.getElementById("lang-toggle");
    if (toggle) {
      toggle.textContent = ar ? "English" : "العربية";
      toggle.setAttribute("lang", ar ? "en" : "ar");
      var label = t(ar ? "lang_switch_to_en" : "lang_switch_to_ar");
      if (label) {
        toggle.setAttribute("aria-label", label);
      }
    }
  }

  /* ---------- the release, read at runtime ---------- */

  function formatSize(bytes) {
    if (!bytes) {
      return "";
    }
    var mb = bytes / (1024 * 1024);
    if (mb >= 1) {
      return (mb >= 10 ? Math.round(mb) : Math.round(mb * 10) / 10) + " MB";
    }
    return Math.max(1, Math.round(bytes / 1024)) + " KB";
  }

  function findAsset(name) {
    var release = state.release;
    if (!release || !release.assets) {
      return null;
    }
    for (var i = 0; i < release.assets.length; i += 1) {
      if (release.assets[i].name === name) {
        return release.assets[i];
      }
    }
    return null;
  }

  function systemLabel(system) {
    if (!system || !SYS_KEYS[system]) {
      return "";
    }
    var value = t(SYS_KEYS[system].name);
    return value != null ? value : SYSTEMS[system].label;
  }

  function systemNote(system) {
    if (!system || !SYS_KEYS[system]) {
      return "";
    }
    var value = t(SYS_KEYS[system].note);
    return value != null ? value : SYSTEMS[system].note;
  }

  function setStatus(mode, tag) {
    state.status = { mode: mode, tag: tag || "" };
    renderStatus();
  }

  function renderStatus() {
    var line = document.getElementById("release-status");
    if (!line) {
      return;
    }
    var text = "";
    if (state.status.mode === "checking") {
      text = t("status_checking") || "";
    } else if (state.status.mode === "failed") {
      text = t("status_failed") || "";
    } else if (state.status.mode === "ok") {
      text = (t("status_latest") || "Latest release: ") + state.status.tag;
    }
    line.textContent = text;
  }

  /* Older markup names an exact file; map it back to a platform so the
     lookup still works when the release renames its assets. */
  function assetSystem(name) {
    var n = String(name || "").toLowerCase();
    if (n.indexOf("checksums") > -1) {
      return null;
    }
    if (n.indexOf("win") > -1) {
      return n.indexOf("arm") > -1 ? "win-arm64" : "win-x64";
    }
    if (n.indexOf("mac") > -1) {
      return n.indexOf("intel") > -1 ? "mac-intel" : "mac-arm";
    }
    if (n.indexOf("linux") > -1) {
      return "linux-x64";
    }
    return null;
  }

  function fillLinks() {
    var missing = t("missing_note") || "";

    each(document.querySelectorAll("[data-asset]"), function (link) {
      var name = link.getAttribute("data-asset");
      var sizeCell = link.querySelector("[data-size]");
      var fileCell = link.querySelector("[data-file]");
      var asset = null;

      if (name === "checksums") {
        asset = findAsset(CHECKSUMS[state.system] || "") || findAsset("checksums-windows-x64.txt");
        if (!asset && state.release && state.release.assets) {
          for (var i = 0; i < state.release.assets.length; i += 1) {
            if (state.release.assets[i].name.indexOf("checksums-") === 0) {
              asset = state.release.assets[i];
              break;
            }
          }
        }
      } else {
        asset = findForSystem(assetSystem(name), /portable/.test(String(name).toLowerCase()) ? "zip" : null);
      }

      if (asset) {
        link.href = asset.browser_download_url;
        link.classList.remove("is-missing");
        if (fileCell) {
          fileCell.textContent = asset.name;
        }
        if (sizeCell) {
          sizeCell.textContent = formatSize(asset.size);
        }
      } else {
        link.href = LATEST;
        link.classList.add("is-missing");
        if (sizeCell) {
          sizeCell.textContent = state.release ? missing : "";
        }
      }
    });
  }

  /* Put the card for the visitor's own system at the top of the list, so the
     download they need is the first one they can click. */
  function orderPlatforms() {
    var list = document.querySelector(".platforms");
    if (!list || !state.system) {
      return;
    }
    var items = list.querySelectorAll("li");
    for (var i = 0; i < items.length; i += 1) {
      var link = items[i].querySelector("[data-asset]");
      if (link && assetSystem(link.getAttribute("data-asset")) === state.system) {
        if (items[i] !== list.firstElementChild) {
          list.insertBefore(items[i], list.firstElementChild);
        }
        return;
      }
    }
  }

  function fillPrimaryButtons() {
    var system = state.system;
    var label;
    var sub;
    var href = RELEASES;

    if (system) {
      var asset = findForSystem(system);
      label = (t("download_for") || "Download for") + " " + systemLabel(system);
      if (asset) {
        href = asset.browser_download_url;
        sub = systemNote(system) + " · " + formatSize(asset.size);
      } else {
        href = LATEST;
        sub = t("missing_note") || "Not in this release yet";
      }
    } else {
      label = t("download_choose") || "Choose your download";
      sub = t("download_choose_sub") || "";
    }

    var pairs = [
      ["main-download", "main-download-label", "main-download-sub"],
      ["main-download-2", "main-download-label-2", "main-download-sub-2"]
    ];

    each(pairs, function (ids) {
      var link = document.getElementById(ids[0]);
      var labelCell = document.getElementById(ids[1]);
      var subCell = document.getElementById(ids[2]);
      if (link) {
        link.href = href;
      }
      if (labelCell) {
        labelCell.textContent = label;
      }
      if (subCell) {
        subCell.textContent = sub;
      }
    });
  }

  function fillVersion() {
    var pill = document.getElementById("version-pill");
    if (!pill || !state.version) {
      return;
    }
    pill.textContent = (state.lang === "ar" ? "release " : "Version ") + state.version;
  }

  function fillNote() {
    var note = document.getElementById("cta-note");
    if (!note) {
      return;
    }
    var value = t(state.mobile ? "cta_note_mobile" : "cta_note");
    if (value == null) {
      value = note.getAttribute("data-en-text") || note.textContent;
    }
    note.textContent = value;
  }

  function renderDynamic() {
    fillVersion();
    fillNote();
    fillPrimaryButtons();
    fillLinks();
    orderPlatforms();
    renderStatus();
  }

  function loadRelease() {
    if (!window.fetch) {
      setStatus("failed");
      return;
    }
    setStatus("checking");
    fetch(API, { headers: { Accept: "application/vnd.github+json" } })
      .then(function (response) {
        if (!response.ok) {
          throw new Error("HTTP " + response.status);
        }
        return response.json();
      })
      .then(function (release) {
        state.release = release;
        state.version = String(release.tag_name || "").replace(/^v/i, "");
        setStatus("ok", release.tag_name || "");
        renderDynamic();
      })
      .catch(function () {
        state.release = null;
        setStatus("failed");
        renderDynamic();
      });
  }

  /* ---------- which system is this ---------- */

  function appleGraphics() {
    /* true for an Apple GPU (Apple Silicon), false for Intel or AMD, null if unknown */
    try {
      var canvas = document.createElement("canvas");
      var gl = canvas.getContext("webgl") || canvas.getContext("experimental-webgl");
      if (!gl) {
        return null;
      }
      var info = gl.getExtension("WEBGL_debug_renderer_info");
      if (!info) {
        return null;
      }
      var renderer = String(gl.getParameter(info.UNMASKED_RENDERER_WEBGL) || "");
      if (/Apple\s+(M\d|GPU)/i.test(renderer)) {
        return true;
      }
      if (/Intel|AMD|Radeon|NVIDIA|GeForce|Mali|Adreno/i.test(renderer)) {
        return false;
      }
      return null;
    } catch (error) {
      return null;
    }
  }

  function fromUserAgent(ua) {
    if (/iPhone|iPad|iPod|Android/i.test(ua)) {
      return null;
    }
    if (/Windows/i.test(ua)) {
      return /ARM/i.test(ua) ? "win-arm64" : "win-x64";
    }
    if (/Linux|X11|CrOS/i.test(ua)) {
      return /aarch64|arm/i.test(ua) ? null : "linux-x64";
    }
    if (/Mac OS X|Macintosh/i.test(ua)) {
      return appleGraphics() === false ? "mac-intel" : "mac-arm";
    }
    return null;
  }

  function detectSystem() {
    return new Promise(function (resolve) {
      var ua = navigator.userAgent || "";
      var touch = (navigator.maxTouchPoints || 0) > 1;

      /* An iPad reports itself as a Macintosh, so a touch Mac is a tablet. */
      if (/Macintosh/.test(ua) && touch) {
        resolve(null);
        return;
      }

      /* A phone or tablet never runs the program itself, whatever the client
         hints say about the platform behind it. */
      if (/iPhone|iPad|iPod|Android/i.test(ua)) {
        resolve(null);
        return;
      }

      if (navigator.userAgentData && navigator.userAgentData.getHighEntropyValues) {
        navigator.userAgentData
          .getHighEntropyValues(["architecture", "bitness", "platform"])
          .then(function (data) {
            var platform = String(data.platform || "").toLowerCase();
            var arch = String(data.architecture || "").toLowerCase();
            if (platform === "windows") {
              resolve(arch === "arm" ? "win-arm64" : "win-x64");
            } else if (platform === "macos") {
              resolve(arch === "arm" ? "mac-arm" : "mac-intel");
            } else if (platform === "linux") {
              resolve(arch === "arm" ? null : "linux-x64");
            } else if (platform === "android" || platform === "ios") {
              resolve(null);
            } else {
              resolve(fromUserAgent(ua));
            }
          })
          .catch(function () {
            resolve(fromUserAgent(ua));
          });
        return;
      }

      resolve(fromUserAgent(ua));
    });
  }

  /* ---------- the demo video, only when the file is there ---------- */

  function probeVideo() {
    var section = document.getElementById("video");
    if (!section || !window.fetch) {
      return;
    }
    fetch(VIDEO, { method: "HEAD" })
      .then(function (response) {
        if (response.ok) {
          section.hidden = false;
        }
      })
      .catch(function () {});
  }

  /* ---------- the language switch ---------- */

  function remember(lang) {
    try {
      window.localStorage.setItem(STORE_KEY, lang);
    } catch (error) {
      /* a private window can refuse storage; the page still switches */
    }
  }

  function preferredLanguage() {
    var asked = /[?&]lang=(ar|en)(&|$)/.exec(window.location.search);
    if (asked) {
      return asked[1];
    }
    var saved = null;
    try {
      saved = window.localStorage.getItem(STORE_KEY);
    } catch (error) {
      saved = null;
    }
    if (saved === "ar" || saved === "en") {
      return saved;
    }
    var list = navigator.languages && navigator.languages.length ? navigator.languages : [navigator.language || "en"];
    for (var i = 0; i < list.length; i += 1) {
      if (/^ar\b/i.test(list[i])) {
        return "ar";
      }
    }
    return "en";
  }

  function setLanguage(lang, save) {
    state.lang = lang === "ar" ? "ar" : "en";
    applyDocumentLanguage();
    applyText();
    renderDynamic();
    if (save) {
      remember(state.lang);
    }
  }

  function start() {
    var root = document.documentElement;
    root.setAttribute("data-en-title", document.title);
    var description = document.querySelector('meta[name="description"]');
    if (description) {
      description.setAttribute("data-en-content", description.getAttribute("content") || "");
    }
    var note = document.getElementById("cta-note");
    if (note) {
      note.setAttribute("data-en-text", note.textContent);
    }

    collect();
    state.mobile = /iPhone|iPad|iPod|Android/i.test(navigator.userAgent || "") ||
      ((navigator.maxTouchPoints || 0) > 1 && /Macintosh/.test(navigator.userAgent || ""));

    setLanguage(preferredLanguage(), false);

    var toggle = document.getElementById("lang-toggle");
    if (toggle) {
      toggle.addEventListener("click", function () {
        setLanguage(state.lang === "ar" ? "en" : "ar", true);
      });
    }

    if (state.mobile) {
      var other = document.getElementById("other-downloads");
      if (other) {
        other.open = true;
      }
    }

    detectSystem().then(function (system) {
      state.system = system;
      renderDynamic();
    });

    loadRelease();
    probeVideo();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
})();
