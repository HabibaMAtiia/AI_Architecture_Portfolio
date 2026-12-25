"""Fixed replies in English and Arabic. They cost no model tokens."""
import re

TEXT = {
    "hello": ("Hello, and welcome to Rawaj. I can help with our policies, your orders, or choosing a scent.",
              "أهلًا بك في رواج. أقدر أساعدك في السياسات أو طلباتك أو اختيار عطر يناسبك."),
    "welcome": ("You're welcome. Anything else I can help with?", "العفو. هل تحتاج أي مساعدة أخرى؟"),
    "off_topic": ("I can only help with Rawaj products, policies and orders. Is there something there I can do for you?",
                  "أقدر أساعد في منتجات رواج وسياساتها وطلباتك فقط. هل تحتاج شيئًا منها؟"),
    "no_answer": ("I don't know that from our documents, and I'd rather not guess. Would you like me to connect you to an agent?",
                  "ما عندي إجابة مؤكدة من مستنداتنا، وما أحب أخمّن. تحب أحولك لموظف؟"),
    "search_down": ("I can't look that up right now. Our policies are at rawaj.example/help, and I can connect you to an agent. I can still check your orders.",
                    "ما أقدر أبحث الآن. سياساتنا موجودة على rawaj.example/help، وأقدر أحولك لموظف أو أتابع طلبك."),
    "model_down": ("I'm having trouble answering right now. Our FAQ is at rawaj.example/help, or you can reach an agent there.",
                   "عندي مشكلة في الرد الآن. تجد الأسئلة الشائعة على rawaj.example/help، وتقدر تتواصل مع موظف من هناك."),
    "cheapest": ("{name} at {price} SAR is already the lowest-priced option that fits what you asked for [{id}].",
                 "{name} بسعر {price} ريال هو أقل سعر عندنا يناسب طلبك [{id}]."),
    "handoff": ("I'm passing this to one of our agents with a summary of our chat, so you won't have to repeat yourself.",
                "بحولك لأحد موظفينا مع ملخص للمحادثة، عشان ما تحتاج تعيد كلامك."),
    "no_order": ("I can't find that order on your account. Please check the number, or I can connect you to an agent.",
                 "ما لقيت هذا الطلب في حسابك. تأكد من الرقم، أو أحولك لموظف."),
    "status": ("Order {id} ({items}) is **{status}**.", "الطلب {id} ({items}) حالته: **{status}**."),
    "expected": (" Expected delivery: {expected}.", " موعد التوصيل المتوقع: {expected}."),
    "not_delivered": ("Order {id} has not been delivered yet, so a return can't start. I can connect you to an agent.",
                      "الطلب {id} لم يصل بعد، فلا يمكن بدء الإرجاع. أقدر أحولك لموظف."),
    "too_late": ("Order {id} was delivered {days} days ago, past the {window}-day return window (RET-1). If it arrived damaged or wrong, an agent can review it.",
                 "الطلب {id} وصل قبل {days} يوم، وانتهت مدة الإرجاع وهي {window} يوم (RET-1). إذا وصل تالفًا أو خطأ، يراجعه موظف."),
    "eligible": ("Order {id} was delivered {days} days ago, inside the {window}-day window (RET-1). If it is still sealed, it can be returned. An agent has to approve the refund. Shall I connect you?",
                 "الطلب {id} وصل قبل {days} أيام، ضمن مدة الإرجاع وهي {window} يوم (RET-1). إذا كان مغلقًا يمكن إرجاعه، ويوافق على الاسترداد موظف. تحب أحولك؟"),
}
STATUS_AR = {"out for delivery": "خرج للتوصيل", "delivered": "تم التوصيل", "preparing": "قيد التجهيز",
             "today": "اليوم", "in 2 days": "خلال يومين"}


def is_arabic(text: str) -> bool:
    return bool(re.search(r"[\u0600-\u06FF]", text))


def say(key: str, arabic: bool, **values) -> str:
    if arabic:
        values = {k: STATUS_AR.get(v, v) for k, v in values.items()}
    return TEXT[key][int(arabic)].format(**values)
