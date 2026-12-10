"""Arabic text for the pages other devices see.

The window is translated through the language files; the share page, the player
and the login page are rendered by the server, so their strings live here. A
missing entry falls back to the English text rather than showing a raw key.
"""

from __future__ import annotations

ARABIC = {
    # Header and page frame
    "Share files with anyone on your local network.": "شارك الملفات مع أي جهاز على شبكتك المحلية.",
    "Online": "متصل",
    "Sign out": "تسجيل الخروج",
    "TV mode": "وضع التلفاز",
    "Turn on television mode": "تشغيل وضع التلفاز",
    "Turn off television mode": "إيقاف وضع التلفاز",
    "Switch to dark mode": "التحويل إلى المظهر الداكن",
    "Switch to light mode": "التحويل إلى المظهر الفاتح",
    "Skip to content": "انتقل إلى المحتوى",
    "Display settings": "إعدادات العرض",
    "Show dates": "إظهار التواريخ",
    "Show file sizes": "إظهار أحجام الملفات",
    "Show file icons": "إظهار أيقونات الملفات",
    "View": "طريقة العرض",
    "Close": "إغلاق",
    # Device name card
    "Name this device": "سمِّ هذا الجهاز",
    "Give this device a name so the share can show who is connected and so a video resumes where you left it on this device.": (
        "أعطِ هذا الجهاز اسمًا ليظهر في قائمة الأجهزة المتصلة، وليتابع الفيديو من حيث توقفت عليه."
    ),
    "Device name": "اسم الجهاز",
    "Save name": "حفظ الاسم",
    # Upload card
    "Upload File": "رفع ملف",
    "Choose files to upload": "اختر الملفات التي تريد رفعها",
    "Upload": "رفع",
    "You can also drag and drop files here.": "يمكنك أيضًا سحب الملفات وإفلاتها هنا.",
    "Upload progress": "تقدُّم الرفع",
    # Files card
    "Shared Files": "الملفات المشاركة",
    "Download all as zip": "تنزيل الكل كملف مضغوط",
    "List view": "عرض قائمة",
    "Grid view": "عرض شبكي",
    "Search files": "البحث في الملفات",
    "Search files...": "ابحث في الملفات...",
    "Clear search": "مسح البحث",
    "No files match your search.": "لا توجد ملفات تطابق بحثك.",
    "This folder is empty.": "هذا المجلد فارغ.",
    "Folder path": "مسار المجلد",
    "Ahmed's phone": "هاتف أحمد",
    "Files are shared only within your local network.": "الملفات مشتركة داخل شبكتك المحلية فقط.",
    # Continue watching
    "Continue watching": "متابعة المشاهدة",
    "watched": "تمت مشاهدته",
    # Row actions
    "Guest link": "رابط ضيف",
    "Download": "تنزيل",
    "Rename": "إعادة تسمية",
    "Delete": "حذف",
    # Preview
    "Open original": "فتح الأصل",
    "Close preview": "إغلاق المعاينة",
    # Player page
    "Back to files": "العودة إلى الملفات",
    "Download the file instead": "تنزيل الملف بدلًا من ذلك",
    "Open the raw file": "فتح الملف مباشرة",
    "This browser cannot play this file": "هذا المتصفح لا يستطيع تشغيل هذا الملف",
    "Resume where you left off": "المتابعة من حيث توقفت",
    # Login page
    "Password": "كلمة المرور",
    "Sign in": "تسجيل الدخول",
    "Wrong password. Try again.": "كلمة المرور غير صحيحة. حاول مرة أخرى.",
    "Too many attempts. Wait a moment and try again.": "محاولات كثيرة. انتظر قليلًا ثم حاول مرة أخرى.",
}


def is_arabic(language: str | None) -> bool:
    return bool(language) and str(language).lower().startswith("ar")


def file_count(count: int, language: str | None) -> str:
    """The "5 files" label, with the plural each language actually uses."""
    if is_arabic(language):
        if count == 0:
            return "لا ملفات"
        if count == 1:
            return "ملف واحد"
        if count == 2:
            return "ملفان"
        if count <= 10:
            return f"{count} ملفات"
        return f"{count} ملفًا"
    return f"{count} file" if count == 1 else f"{count} files"


def translate(text: str, language: str | None) -> str:
    """Arabic when the share is set to Arabic, otherwise the text as written."""
    if is_arabic(language):
        return ARABIC.get(text, text)
    return text
