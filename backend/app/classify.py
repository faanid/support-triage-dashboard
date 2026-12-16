"""Deterministic triage for Persian, English and Finglish support messages."""
from __future__ import annotations

import re
import unicodedata

import pandas as pd

from .dedup import PERSIAN_LETTER_VARIANTS

_REQUESTS = (
    ("refund",
     r"(?:want|need|request(?:ing)?|ask(?:ing)? for|would like|get|issue|process|give me) (?:a |my |the )?refund|"
     r"refund (?:me|my|this|the order|for|due to|status|pending)|please refund|refund please$|where is my refund|"
     r"(?:when|how long) (?:will|does) (?:my |the )?(?:money|refund) (?:go back|come back|be returned|be credited|arrive)|"
     r"refund (?:ro |ra )?(?:be|to) (?:my |the )?(?:wallet|card|account)|"
     r"(?:پول|وجه|مبلغ)(?:م)?(?: \w+){0,4} (?:کی|چه زمانی) (?:به (?:حساب|کارتم|حسابم|کارت) )?(?:برمی ?گردد|برمی ?گرده)|"
     r"(?:want|need) (?:my )?money back|return my money|"
     r"بازگشت وجه|استرداد(?: وجه)?|برگشت پول|پولم (?:رو|را) پس|"
     r"(?:درخواست|پیگیری) (?:مرجوعی|عودت)|مرجوع کنم|پس بدم|"
     r"(?:پولم?|مبلغ|وجه) (?:را |رو )?(?:برگردانید|برگردونید|پس بدید)|"
     r"return (?:an?|the|my|this) (?:item|order|product)|return (?:window|policy)|"
     r"bargasht (?:pool|pol|vajh)|p(?:oo|u|o)lam (?:ro |ra )?(?:pas|bargard[ou]+ni[dn])|"
     r"(?:kala|sefaresh)(?:m|am)? (?:ro |ra )?pas (?:bedam|bedim)|pas bedid"),
    ("product_quality",
     r"(?:want|need|send(?: me)?|request|get) (?:a |the )?replacement|"
     r"replace (?:it|this|the|my)|replacement (?:please|request)|"
     r"(?:درخواست|لطفا) تعویض|تعویض (?:کنید|کنم|بشه)|(?:کالا|محصول|جنس) (?:را |رو )?عوض (?:کنید|کنم)|"
     r"جایگزین (?:بفرستید|می خوام)|taviz (?:konid|konam|mikham|mishe)"),
    ("account",
     r"reset (?:my |the )?password|recover (?:my |the )?account|"
     r"(?:edit|update|change|correct) (?:my |the )?(?:profile|email address|username)|"
     r"بازیابی (?:حساب|رمز)|تغییر (?:رمز|شماره موبایل)|reset ramz|bazyabi hesab"),
    ("payment",
     r"send (?:me )?(?:the |my |an )?(?:invoice|receipt)|"
     r"(?:accept|offer|support|allow|pay) cash on delivery|(?:can|may) i pay (?:in cash|on delivery)|"
     r"ارسال (?:رسید|فاکتور)|(?:رسید|فاکتور) (?:می خوام|بفرستید)|(?:faktor|factor) (?:mikhastam|lotfan)"),
    ("delivery",
     r"(?:track|locate) (?:my |the )?(?:order|parcel|package|shipment)|"
     r"where (?:is|s) my (?:order|parcel|package)|(?:tracking|delivery) (?:update|status)|"
     r"do you deliver|when (?:will|does) (?:my |the )?(?:package|order|parcel) arrive|"
     r"پیگیری (?:بسته|ارسال|مرسوله|سفارش)|(?:بسته|سفارش)(?: ام|م)? (?:کجاست|(?:کی|چه زمانی) می ?رس(?:ه|د))"),
)
_SYMPTOMS = (
    ("account",
     r"(?:can t|cannot|unable to) (?:log in|login|sign in)|"
     r"(?:forgot|forget) (?:my |the )?password|"
     r"(?:account|password) (?:was |is )?(?:hacked|locked|compromised|stolen)|"
     r"unauthori[sz]ed (?:login|access)|someone (?:else )?(?:logged|signed) in|"
     r"(?:وارد حساب|وارد اکانت) (?:نمی شم|نمیشم|نمی شوم)|حساب(?:م)? هک|"
     r"(?:حساب|اکانت)(?: کاربری)?(?: ام|م)? (?:مسدود|قفل|غیرفعال)|"
     r"(?:لینک|کد) (?:تایید|فعال سازی)|(?:verification|activation|password reset|otp) (?:link|code)|"
     r"(?:name|email|address) (?:is )?(?:wrong|incorrect) (?:in|on) my profile|"
     r"(?:account|profile) (?:is |was )?(?:blocked|disabled)|"
     r"رمز(?:م)? (?:یادم نیست|فراموش)|(?:login|vorood|vared) (?:nemishe|nemisham|nemitonam)"),
    ("refund",
     r"refund (?:has |was |is )?(?:not|never) (?:arrived|received|processed)|refund (?:hasn t|wasn t|isn t) (?:arrived|received|processed)|"
     r"waiting for (?:my |the |a )?refund|refund (?:delay|delayed)|"
     r"(?:پولم?|وجه|مبلغ) (?:برنگشته|برنگشت|برنگردونده)|pool(?:am)? (?:bar nagashte|barnagashte)"),
    ("payment",
     r"(?:charged|debited|paid|billed) twice|double (?:charge|charged|payment)|"
     r"(?:payment|transaction) (?:failed|declined|pending)|card (?:was )?(?:declined|charged)|"
     r"(?:unrecogni[sz]ed|unauthori[sz]ed|unexpected|duplicate|incorrect) (?:card )?(?:charge|transaction)|"
     r"(?:از )?(?:حساب|کارت)(?:م| ام)? (?:کسر|برداشت|کم) شد(?:ه)?|"
     r"(?:مبلغ|پول) (?:کسر|کم) شد(?:ه)?|(?:kif ?p(?:oo|u|o)l)(?:am)?|"
     r"wallet (?:balance|top up|credit)|(?:top up|credit) (?:my |the )?wallet|"
     r"موجودی (?:کیف پول|حساب)(?:م)?|کیف پول(?:م)? (?:خالی|صفر) شده|"
     r"دو ?بار (?:پرداخت|کم شد|برداشت)|(?:کسر|برداشت) (?:وجه|مبلغ)|پرداخت (?:ناموفق|نشد)|"
     r"do bar (?:pardakht|kam shod)|pardakht (?:nashod|nashode|namovafagh)"),
    ("product_quality",
     r"wrong (?:item|product|size|colour|color)|different item|"
     r"(?:item|product|device) (?:is |was |arrived )?(?:broken|damaged|defective|unsafe)|"
     r"arrived (?:broken|damaged)|(?:کالا|محصول|جنس) (?:خراب|شکسته|معیوب|تقلبی|اشتباه)|"
     r"(?:رنگ|سایز|مدل) اشتباه|کار نمی ?کنه|کار نمی ?کند|"
     r"جرقه (?:زد|می ?زند|می ?زنه)|بوی سوختگی|باتری (?:باد کرده|متورم)|"
     r"(?:screen|display) (?:has a crack|is cracked)|(?:device|product|item|screen) (?:won t|will not|doesn t) turn on|"
     r"(?:device|charger|battery|appliance) (?:is |keeps )?(?:overheat(?:s|ing)?|spark(?:s|ing)?)|"
     r"(?:missing|without) (?:\w+ )?(?:screws?|parts?|pieces?|accessories)|"
     r"(?:screws?|parts?|pieces?|accessories) (?:are |were |is )?missing|"
     r"(?:kala|jens) (?:kharab|shekaste|eshtebah)"),
    ("delivery",
     r"marked (?:as )?delivered|(?:never|not|hasn t|didn t) arriv(?:e|ed)|"
     r"(?:package|parcel|order) (?:is |was )?(?:late|missing|lost|delayed)|"
     r"تحویل (?:ندادن|نشده)|(?:بسته|سفارش|مرسوله)(?: ام|م)? (?:نرسیده|نرسید|گم شده)|"
     r"(?:shipment|parcel|package) (?:got |went |was )?(?:lost|missing)|"
     r"(?:بسته|مرسوله|سفارش)(?: ام|م)? گم|stuck (?:at|in) (?:the )?warehouse|"
     r"(?:tahvil|ersal) (?:nashod|nashode)|na?reside?h?|narsideh?"),
)
_TOPICS = (
    ("other", r"(?:everything|all) (?:is|was) (?:fine|good|great|okay|ok)(?: thanks| thank you)?$"),
    ("refund", r"refund|money back|مرجوعی|مرجوع|عودت|bargasht"),
    ("account", r"account|password|login|log in|sign in|otp|حساب کاربری|اکانت|رمز|ورود|کد تایید|hesab|ramz"),
    ("payment",
     r"payment|charged|wallet|invoice|پرداخت|کیف پول|فاکتور|تراکنش|درگاه|pardakht|faktor|factor"),
    ("product_quality",
     r"broken|damaged|defective|quality|fake|replacement|installation|"
     r"خراب|شکسته|کیفیت|معیوب|تقلبی|رنگ|راهنما|نصب|تعویض|kharab|shekaste|rang|taviz"),
    ("delivery",
     r"delivery|delivered|shipping|courier|tracking|package|parcel|"
     r"ارسال|تحویل|مرسوله|پیک|بسته|پست|رهگیری|tahvil|ersal|poste"),
)
_TIERS = [
    [(category, re.compile(rf"\b(?:{pattern})\b")) for category, pattern in rules]
    for rules in (_REQUESTS, _SYMPTOMS, _TOPICS)
]
_WORDS = re.compile(r"[^\W_]+")
_DECLINED_REFUND = re.compile(
    r"\b(?:(?:don t|do not) (?:want|need|request)|not asking for) (?:a |my |the )?refund\b"
)


def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFC", text).lower().translate(PERSIAN_LETTER_VARIANTS).replace("أ", "ا")
    return " ".join(_WORDS.findall(text))


def classify_keywords(subject: str, body: str) -> str:
    fields = [_DECLINED_REFUND.sub(" ", _normalize(field)) for field in (body, subject)]
    for tier in _TIERS:
        for field in fields:
            for category, pattern in tier:
                if pattern.search(field):
                    return category
    return "other"


def classify_messages(df: pd.DataFrame) -> pd.Series:
    """Return one category per row, retaining the supplied index."""
    return pd.Series(
        [classify_keywords(subject, body) for subject, body in zip(df["subject"], df["body"])],
        index=df.index,
        dtype=object,
    )
