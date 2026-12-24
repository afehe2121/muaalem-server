# بروتوكول التسجيلات للتقييم | Recording protocol for evaluation

> هذه وثيقة **مقترحة**. الأرقام فيها (عدد التسجيلات، الحد الأدنى لكل خانة) خطة للبدء وليست معياراً معتمداً.
> This is a **proposal**. The numbers (recordings, minimum per cell) are a starting plan, not an approved standard.

## 1. الهدف | Purpose

- ما نريد معرفته: هل يكتشف النظام الأخطاء المزروعة في القراءة، وهل ينبّه على قراءة صحيحة بالخطأ؟
- التسجيلات **للاختبار فقط**. لا نشرها، ولا نرفعها لأي موقع عام، ونحذفها بعد الاستخدام.
- لا توجد حتى الآن أي نسبة دقة. الأرقام ستأتي من هذه التسجيلات فقط.

- What we want to know: does the checker catch the errors we add to a reading, and does it wrongly flag a correct reading?
- Recordings are **for testing only**. They are not published, not uploaded to any public site, and deleted after use.
- No accuracy figure exists yet. Figures will come only from these recordings.

## 2. الخانات | Cells

كل نوع خطأ × كل فئة قارئ = خانة. | Each error type × each speaker group = one cell.

- أنواع الخطأ | Error types: `substitution` (إبدال حرف), `deletion` (حذف كلمة/حرف), `insertion` (زيادة), `vowel` (حركة خاطئة), `madd` (مدّ أطول أو أقصر من المطلوب), `tajweed` (حكم تجويد آخر).
- فئات القراء | Speaker groups: `man` (رجل بالغ)، `woman` (امرأة بالغة)، `child` (طفل؛ حدّد الفئة العمرية مع المعلّم، مقترح 7 إلى 12 سنة).

### الحد الأدنى المقترح | Proposed minimum

- **30 خطأ مُعلَّماً على الأقل في كل خانة** (نوع خطأ + فئة) قبل أن نثق بأي نسبة فيها.
- **3 قراء مختلفين على الأقل** في كل فئة، حتى لا تأتي النتيجة من صوت واحد.
- **30 تسجيلاً لقراءة صحيحة على الأقل** في كل فئة، لقياس الإنذار الخاطئ (الرفض الخاطئ للقراءة الصحيحة).
- الخانة التي تقل عن الحد تظهر في التقرير بعلامة "low N"، ولا تُستعمل للحكم.
- `tajweed`: التسمية بحكم التجويد صعبة. نبدأ بعينة تجريبية فقط، ولا نعلن دقة في أحكام التجويد قبل دراسة مستقلة.

- **At least 30 labelled errors in each cell** (error type + group) before a rate from that cell is trusted.
- **At least 3 different readers** per group, so one voice does not decide the result.
- **At least 30 correct readings** per group, to measure false rejects.
- Cells below the minimum are marked "low N" in the report and are not used for decisions.
- `tajweed`: labelling tajweed rules is hard. Start with a small pilot only. No tajweed accuracy is claimed before a separate study.

## 3. قائمة أخطاء الفاتحة | Al-Fatiha error list

الكلمات تُعدّ من 0 بالترتيب، كما تظهر في قائمة `words` في الرد. يُكتب رقم الكلمة في ملف التعليم.
Words are counted from 0 in the order shown in the `words` list of the response. The labeller writes the word index.

| النوع | مثال للقراءة المتعمّدة الخاطئة | Example of an injected error |
|---|---|---|
| إبدال | إبدال حرف بحرف قريب في المخرج، مثلاً ح بـ ه في ٱلْحَمْدُ (1:2) | Replace a letter with a close one, e.g. ح with ه in ٱلْحَمْدُ (1:2) |
| حذف | ترك كلمة كاملة، مثلاً ٱلرَّحْمَـٰنِ (1:3) | Skip a whole word, e.g. ٱلرَّحْمَـٰنِ (1:3) |
| زيادة | إضافة كلمة بين الآيات أو داخلها | Add an extra word inside or between ayat |
| حركة | تغيير الحركة، مثلاً كسرة بدل فتحة في ٱلرَّحِيمِ (1:3) | Change a vowel, e.g. fatha instead of kasra in ٱلرَّحِيمِ (1:3) |
| مدّ | مدّ أطول أو أقصر من عدد الحركات المضبوط في الإعداد (مثل ٱلْعَـٰلَمِينَ 1:2) | Madd longer or shorter than the set count (e.g. ٱلْعَـٰلَمِينَ 1:2) |
| تجويد | حكم آخر غير المطلوب، تجريبي فقط | Another tajweed rule, pilot only |

- كل تسجيل يُسجَّل معه إعداد المدود المستعمل (monfasel / mottasel / aared)، لأن قيمة الإعداد تغيّر النتيجة.
- Each recording must note the madd settings used (monfasel / mottasel / aared), because the setting changes the result.
- يقرأ القارئ الآيات كاملة، ثم تُكرّر القراءة بخطأ واحد فقط لكل تسجيل، حتى لا تختلط الأخطاء.
- The reader recites full ayat. Each recording carries one injected error only, so errors do not mix.

## 4. الموافقة لتسجيلات الأطفال | Consent for children's recordings

نص الموافقة (يوقّعه ولي الأمر أو الوصي، ويُحفظ خارج المستودع):

> أوافق على تسجيل صوت طفلي/ابنتي أثناء قراءة آيات من القرآن، لغرض **اختبار** برنامج التحقق من التلاوة فقط.
> أفهم أن التسجيل يُعرف برمز فقط وليس باسم، ولا يُنشر ولا يُرفع إلى أي موقع عام، ولا يُستعمل لغير هذا الاختبار،
> وسيُحذف بعد الانتهاء من التعليم والاختبار. يحق لي أن أسحب موافقتي في أي وقت قبل الحذف، وأن أطلب الحذف.

> I agree that my child's voice may be recorded while reciting Quran verses, only to **test** the recitation checker.
> The recording is identified by a code, not a name. It will not be published or uploaded to any public site, is not used for anything else,
> and will be deleted after labelling and testing. I may withdraw consent at any time before deletion and ask for deletion.

- الملف الذي يربط رمز الموافقة (`consent_id`) بالاسم يُحفظ منفصلاً عن التسجيلات وعن المستودع.
- The file that links `consent_id` to a name is kept apart from the recordings and from the repository.

## 5. التعليم | Labelling

- يعلّم التسجيلات **معلّم مُتقِن ومُجاز** (محفّظ). المعلّم هو صاحب الحكم، وليس النظام.
- A **proficient, certified teacher (muhaffiz)** labels each recording. The teacher decides, not the system.
- يكتب المعلّم: نوع الخطأ، رقم الكلمة، الحرف، أو "correct" للقراءة الصحيحة.
- The teacher writes: error type, word index, letter, or "correct" for a correct reading.
- مقترح: يُعاد التعليم لعينة 10% من التسجيلات بعد أسبوع، لقياس اتفاق المعلّم مع نفسه.
- Proposal: re-label a 10% sample after one week to check the teacher's consistency.

## 6. التخزين والحذف | Storage and deletion

- التسجيلات خارج المستودع، على جهاز بتشفير القرص، ولا تُرفع إلى أي خدمة عامة أو مشتركة.
- Recordings stay outside the repository, on an encrypted disk, and are never uploaded to a public or shared service.
- ملف التعليم (`manifest`) يحمل أسماء الملفات ورموز الموافقة فقط، بلا أسماء القراء.
- The manifest holds file names and consent codes only, no reader names.
- بعد انتهاء التعليم والاختبار تُحذف التسجيلات. يبقى التقرير (الأرقام فقط) ومعه عدد التسجيلات.
- After labelling and testing, recordings are deleted. The report (numbers only) and the recording count remain.
- التسجيلات المستعملة للتطوير المبدئي للخادم (مثل مقاطع الاختبار المحلية) تُحذف هي أيضاً، ولا تدخل المستودع.
- Clips used for early server testing are deleted too, and never enter the repository.

## 7. التشغيل | Running the evaluation

```bash
python -I eval/run_eval.py --manifest /path/outside/repo/manifest.csv --out /path/outside/repo/reports
```

التقرير يكتب Markdown و JSON. النسبة التي لا توجد لها بيانات تظهر "no data" ولا تظهر كصفر.
The report is Markdown and JSON. A rate with no data shows "no data", never 0%.
