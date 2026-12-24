# خادم فحص التلاوة (مساعد للمعلّم) | Recitation checker server (teacher aid)

## بالعربي

**هذا مساعد فقط.** الحكم النهائي على القراءة للمعلّم (المحفّظ). وهذه ليست فتوى ولا حكماً شرعياً.

هذا الخادم يستقبل تسجيلاً صوتياً لآيات من سورة معيّنة، ويقارنه بالنص المرجعي، ويعطي لكل كلمة حالة:
- **تم التحقق**: سُمعت الكلمة ولم يظهر فيها خطأ بثقة.
- **فيه خطأ محتمل**: ظهر فرق بثقة عالية. هذه نتيجة للمراجعة وليست حكماً.
- **غير متأكد، أعد القراءة**: الفرق غير واضح أو الصوت ضعيف.
- **لم يُسمع هذا الجزء في التسجيل**: لم تُقرأ الكلمة في التسجيل. لا نعتبرها صحيحة أبداً.

المقارنة تتم على **الرموز الصوتية** (الفونيمات) للنص المرجعي وللتلاوة، وليس بتحويل الكلام إلى نص.

### حالة المشروع (مهم)

- **لم تُقَس الدقة بعد.** لا توجد أي نسبة دقة معلنة. ستُقاس فقط بتسجيلات حقيقية (رجال ونساء وأطفال، مع أخطاء مقصودة) حسب `docs/RECORDING_PROTOCOL.md`.
- **يعمل أونلاين فقط.** يحتاج إنترنت لتحميل النموذج عند أول تشغيل. لم يُختبر بدون إنترنت.
- **لم يُختبر على الأجهزة اللوحية** (تابلت).
- **تجريبي.** لا يدّعي دقة في أحكام التجويد. كشف المدود تجريبي.
- سرعة التشغيل على المعالج (CPU) حوالي 5.5 ثانية لكل آية على خيطين (threads)، قيست على هذا الجهاز فقط، وقد تختلف على غيره.
- لم يُبنَ صندوق Docker بعد، لأن Docker غير متوفر على جهاز البناء. ملف `Dockerfile` مراجَع فقط.
- لا توجد واجهة مستخدم في هذا المستودع. هو خادم API فقط.

### إعداد المدود (مهم)

إعدادات المدود (`madd_*`) تُرسل مع كل طلب، والافتراضي 4. تغيير الإعداد يغيّر النتيجة:
في اختبار صغير على تسجيلين من الفاتحة (الآيتان 2 و3، قارئ واحد)، أعطت القيمة `madd_aared_len=2` إنذاراً خاطئاً "مد عارض" عند آخر الآية، والقيمة 4 لم تعطه، والقيمة 6 أعطت فرقاً آخر. هذا اختبار صغير جداً ولا يعني دقة. الافتراضي 4 (القيمة التي يستعملها مكتبة quran-transcript). لا تغيّر القيمة إلا بعد أن يراجع المعلّم النتيجة.

### التشغيل المحلي

```bash
python3.13 -m venv .venv
. .venv/bin/activate
pip install --index-url https://download.pytorch.org/whl/cpu torch==2.16.0
pip install -r requirements.txt
pip install --no-deps quran-muaalem==0.4.6
python -m app                      # يعمل على 127.0.0.1:8000
```

يحتاج أيضاً برنامج `ffmpeg` لفك ملفات MP3 و M4A و WebM و AAC.

الاختبارات:

```bash
pip install -r requirements-dev.txt
python -m pytest                   # اختبار النموذج الحقيقي يُتخطى إذا لم يكن النموذج محفوظاً
```

### الواجهة (API)

- `GET /health`: حالة الخادم.
- `GET /v1/about`: الرخص، رقم إصدار النموذج، النص الذي يُستعمل، والتنبيه.
- `POST /v1/check`: فحص تسجيل. حقول الطلب (multipart):
  - `audio` (ملف صوتي): WAV أو FLAC أو OGG أو MP3 أو M4A أو WebM أو AAC.
  - `surah` (1 إلى 114)، `from_ayah`، `to_ayah`.
  - اختياري: `madd_monfasel_len` (2 إلى 5)، `madd_mottasel_len` و`madd_mottasel_waqf` (4 أو 5 أو 6)، `madd_aared_len` (2 أو 4 أو 6). الافتراضي 4.
- الرد يشمل: `words` (الكلمات المرجعية وحالة كل كلمة)، `findings` (الأخطاء المحتملة: رقم الكلمة، الحرف، نوع الخطأ، المتوقع، المسموع، ثقة مشتقة)، `settings_used`، والتنبيهات.
- وثيقة API تُولَّد تلقائياً على `/docs`.

مثال:

```bash
curl -F audio=@recording.wav -F surah=1 -F from_ayah=2 -F to_ayah=3 http://127.0.0.1:8000/v1/check
```

الثقة (`confidence`) مشتقة من احتمالات النموذج لكل حرف صوتي. لم تُعايَر بعد، فلا تُفهم كنسبة صدق.

### متغيرات البيئة

| المتغير | الافتراضي | المعنى |
|---|---|---|
| `HOST`, `PORT` | `127.0.0.1`, `8000` | عنوان التشغيل (في الحاوية `0.0.0.0` و`7860`) |
| `MUAALEM_THREADS` | `2` | عدد خيوط المعالج للنموذج |
| `MUAALEM_CORS_ORIGINS` | فارغ | مواقع مسموح لها بالطلب، مفصولة بفاصلة |
| `MUAALEM_TRUST_PROXY` | `false` | استعمال `X-Forwarded-For` لمعرفة العميل (فعّله خلف وكيل فقط) |
| `MUAALEM_MAX_UPLOAD_BYTES` | `8388608` (8 MB) | أقصى حجم للملف |
| `MUAALEM_MIN_SECONDS` / `MUAALEM_MAX_SECONDS` | `0.5` / `20` | مدة التسجيل المسموحة |
| `MUAALEM_MAX_AYAT` | `10` | أقصى عدد آيات في الطلب |
| `MUAALEM_RATE_PER_MINUTE` | `30` | طلبات لكل عميل في الدقيقة |
| `MUAALEM_MAX_QUEUE` | `4` | طلبات متزامنة قبل الرد بـ"مشغول" |
| `MUAALEM_ERROR_CONFIDENCE` / `MUAALEM_UNSURE_MEAN_PROB` | `0.7` / `0.5` | عتبات مبدئية، لم تُعايَر |
| `HF_HOME` | مجلد الكاش | مكان نسخة النموذج المحفوظة |

### الخصوصية

- التسجيلات **لا تُحفظ ولا تُسجَّل**. تُفك من الذاكرة، ثم تُحذف. لا تدخل السجلات (logs) ولا الردود.
- اختبار (pytest) يتحقق من عدم كتابة أي ملف صوتي على القرص، ومن عدم ظهور بايتات الصوت في السجلات.
- الخادم لا يرسل التسجيلات إلى أي خدمة خارجية. النموذج يُحمَّل مرة واحدة من HuggingFace بالمراجعة المثبّتة.

### التقييم

مجلد `eval/` فيه أداة تقيس الكشف والإنذار الخاطئ والتردد لكل نوع خطأ ولكل فئة قارئ. تحتاج ملف تعليم (manifest) وتسجيلات معلّمة خارج المستودع. انظر `docs/RECORDING_PROTOCOL.md`. لا توجد أرقام دقة بعد.

### الترخيص والإشعارات

- **النموذج** `obadx/muaalem-model-v3_2` و**مكتبة** `quran-muaalem`: الترخيص QML-1.0 حسب ملف LICENSE في المستودع. بطاقة النموذج على HuggingFace تكتب "other" في البيانات الوصفية، وهذا تناقض في التسمية من الجهة الأصلية. شروط QML تشمل عدم الإعلانات، وعرض تنبيه الذكاء الاصطناعي، والاستعمال وفق مبادئ الشريعة. اقرأ النص الكامل قبل أي نشر.
- نص القرآن من Tanzil (CC BY 3.0) عبر `quran-transcript`، بدون تعديل، والمصدر مذكور في `/v1/about` وفي `NOTICE.md`.
- ترخيص الكود نفسه لم يُختر بعد. انظر `NOTICE.md`.

---

## English (short)

This is a teacher aid, not a religious ruling. The final judgement belongs to the teacher (muhaffiz).

- A FastAPI server. `POST /v1/check` takes a recording and a surah/ayah range and returns per-word status (`checked_ok`, `error`, `unsure`, `not_checked`) and findings. Comparison is done on phonetic scripts, not on text.
- Limits: accuracy is **not measured yet** (it needs recordings from volunteers: men, women and children, with deliberate errors; see `docs/RECORDING_PROTOCOL.md`). **Online only** (the model is downloaded on first start). **Not tested on tablet devices.** **Experimental**: tajweed and Madd checks are not a tajweed ruling. CPU time (about 5.5 s per ayah on 2 threads) was measured on one machine only.
- Madd settings are sent per request (default 4). Changing them changes results; a small test showed a false "Aared Madd" alert with value 2 and none with 4.
- Local run: see the Arabic section above. Tests: `python -m pytest`.
- Dockerfile for a CPU Hugging Face Space (port 7860, non-root, installs ffmpeg): written but **not built** (no container runtime here).
- Licences: the model and quran-muaalem are QML-1.0 (LICENSE file in the model repository; the Hugging Face card metadata says "other"). The base model's card shows MIT. Quran text from Tanzil is CC BY 3.0. See `NOTICE.md`. The server's own licence is not chosen yet.
- Recording protocol for evaluation: `docs/RECORDING_PROTOCOL.md`.
