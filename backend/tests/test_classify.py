import pytest

from app.classify import classify_keywords


@pytest.mark.parametrize(("subject", "body", "category"), [
    ("Late delivery", "My package arrived late. Please issue a refund.", "refund"),
    ("Delivery", "The package is late and I'm asking for a refund.", "refund"),
    ("Refund policy", "I was charged twice for this purchase.", "payment"),
    ("Tracking", "The parcel was marked as delivered, but it never arrived.", "delivery"),
    ("Shipping update", "The wrong item arrived. Please send a replacement.", "product_quality"),
    ("Damaged item", "I don't want a refund. Please send me a replacement.", "product_quality"),
    ("Order", "Someone else logged in and my account is locked.", "account"),
    ("پیگیری بسته", "سفارشم نرسیده و پولم رو پس می‌خوام.", "refund"),
    ("پرداخت", "مبلغ دو بار برداشت شد.", "payment"),
    ("تحویل", "بسته هنوز نرسیده.", "delivery"),
    ("کالا", "رنگ اشتباه فرستادید، لطفا تعویض کنید.", "product_quality"),
    ("ورود", "حسابم هک شده، رمز رو چطور عوض کنم؟", "account"),
    ("salam", "Do bar pardakht shod.", "payment"),
    ("sefaresh", "Baste nareside, lotfan check konid.", "delivery"),
    ("tahvil", "Kala kharab bood, taviz mikham.", "product_quality"),
    ("hesab", "Login nemishe, ramz ro reset kardam.", "account"),
    ("ersal", "Poolam ro pas bedid, baste nareside.", "refund"),
    ("Feedback", "I posted a compliment about the cardamom selection.", "other"),
])
def test_multilingual_support_intent(subject: str, body: str, category: str) -> None:
    assert classify_keywords(subject, body) == category


@pytest.mark.parametrize(("category", "body"), [
    ("product_quality", "شارژر موقع استفاده جرقه زد و بوی سوختگی داد."),
    ("product_quality", "باتری باد کرده و استفاده از آن خطرناک است."),
    ("payment", "مبلغ بیشتر از قیمت از حسابم کسر شده است."),
    ("payment", "پول از حسابم کم شد ولی سفارش ثبت نشد."),
    ("refund", "سفارشم نرسیده، دیگر نمی‌خواهم، پولم را برگردانید."),
    ("account", "حسابم مسدود شده، چطور فعالش کنم؟"),
    ("account", "لینک تأیید ایمیلم منقضی شده."),
    ("delivery", "پرداخت اول ناموفق بود، بعد ثبت شد. فقط بگویید سفارش کی می‌رسد؟"),
    ("payment", "There is an unrecognised charge on my card. Please investigate."),
    ("delivery", "Do you deliver on weekends?"),
    ("refund", "How many days do I have to return an item?"),
    ("product_quality", "The device overheats and sparks. It is a fire hazard."),
    ("product_quality", "I am missing two screws from the box."),
    ("account", "My name is wrong in my profile. Can I edit it?"),
    ("delivery", "Sefaresham hanuz naresideh, lotfan peygiri konid."),
    ("refund", "Poolam ro bargardunid, dige nemikhamesh."),
    ("payment", "Kif poolam ro sharj kardam ama balance taghir nakarde."),
    ("refund", "Mitunam kala ro pas bedam?"),
    ("other", "I want to sell my products on your platform."),
    ("other", "از پشتیبانی تشکر می‌کنم، پیشنهاد من اضافه شدن حالت تاریک است."),
    ("other", "My order arrived quickly. Thank you."),
    ("payment", "My payment failed twice; mostly I need the payment problem sorted."),
    ("product_quality", "I do not want a refund. Please send me a replacement."),
    ("refund", "از خرید پشیمان شدم؛ درخواست بازگشت وجه دارم."),
    ("payment", "An unauthorized transaction appeared yesterday."),
    ("payment", "My account shows the wrong wallet balance."),
    ("other", "I keep a copy of my shopping list in my profile."),
    ("product_quality", "Two parts are missing from the kit."),
    ("delivery", "مرسوله ام گم شده، پیگیری می کنید؟"),
    ("other", "I will return tomorrow with my membership card."),
    ("other", "This dangerous road needs repairs."),
])
def test_support_scenarios(category: str, body: str) -> None:
    assert classify_keywords("", body) == category


@pytest.mark.parametrize(("subject", "body", "category"), [
    ("Please issue a refund", "That was resolved. Please track my parcel.", "delivery"),
    ("Account locked", "There is an unexpected card charge.", "payment"),
    ("Delivery update", "Can I change my username?", "account"),
])
def test_body_intent_breaks_ties(subject: str, body: str, category: str) -> None:
    assert classify_keywords(subject, body) == category


@pytest.mark.parametrize(("subject", "body", "category"), [
    ('', "I returned the item and the refund hasn't arrived.", 'refund'),
    ('', 'When will the money go back to my account after cancellation?', 'refund'),
    ('', 'Do you accept cash on delivery?', 'payment'),
    ('', 'Can you refund it to my wallet instead of my card?', 'refund'),
    ('', "I don't need a replacement; I want my money back.", 'refund'),
    ('', 'I have received the refund. Please track my parcel.', 'delivery'),
    ('', 'The courier crushed the outer carton but the item works fine.', 'delivery'),
    ('', 'I paid twice, but please track my parcel.', 'delivery'),
    ('', 'The parcel was delivered and everything is fine. Thank you.', 'other'),
    ('', 'My password reset code never arrived.', 'account'),
    ('', 'I was billed twice for one purchase.', 'payment'),
    ('', 'کالای سالم به دستم رسید ممنونم.', 'other'),
    ('', 'پول سفارش لغوشده کی به حسابم برمی\u200cگردد؟', 'refund'),
    ('', 'پرداخت در محل دارید؟', 'payment'),
    ('', 'کیف\u200cپولم خالی شده، لطفاً بررسی کنید.', 'payment'),
    ('', 'سفارشم نرسیده ولی فقط می\u200cخواهم پولم را پس بگیرم.', 'refund'),
    ('', 'لطفاً رمز عبورم را بازیابی کنید.', 'account'),
    ('', 'بسته\u200cام تحویل نشده است.', 'delivery'),
    ('', 'pulam ro bargardoonin lotfan', 'refund'),
    ('', 'pardakht dar mahal darid?', 'payment'),
    ('', 'kala shekaste bood, taviz mikham', 'product_quality'),
    ('', 'mersi az poshtibani, hame chi ok bood', 'other'),
    ('', "My screen has a crack and the device won't turn on.", 'product_quality'),
    ('', "My refund was received. I can't log in.", 'account'),
])
def test_additional_intent_regressions(subject: str, body: str, category: str) -> None:
    assert classify_keywords(subject, body) == category
