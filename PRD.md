# PRD: ScopeGuard (MVP)

## 1. المشكلة (The Problem)
المستقلون (Freelancers) يضيعون وقتاً طويلاً أو يقعون في مشاكل مالية ونطاق عمل مفتوح (Scope Creep) عند قبول عروض عمل أو عقود باللغة العربية أو الإنجليزية تحتوي على بنود غامضة أو شروط غير عادلة (مثل: "تعديلات غير محدودة" أو "الدفع بعد الرضا التام").

## 2. الميزة الأساسية الواحدة (Single Core Feature)
أداة ويب من صفحة واحدة: يقوم المستخدم بلصق نص عرض العمل أو العقد (عربي أو إنجليزي)، ويضغط على **تحليل المخاطر**، ليحصل خلال ثوانٍ على تقرير منظم بصيغة واضحة يتكون من 3 أقسام:
1. **المخاطر والبنود الغامضة (Red Flags):** قائمة بالمخاطر المكتشفة مع درجة خطورتها (High / Medium / Low) وسبب خطورتها.
2. **أسئلة توضيحية ذكية:** أسئلة محددة يجب إرسالها للعميل قبل التوقيع أو بدء العمل.
3. **رسالة رد احترافية جاهزة للنسخ:** صياغة مهذبة وحازمة بنفس لغة العقد لتوضيح النقاط الغامضة.

## 3. الـ Tech Stack المختار ولماذا
- **Backend:** Python + FastAPI — خفيف، سريع، ويدمج التحقق الصارم من المدخلات عبر **Pydantic** بشكل أصيل.
- **Frontend:** HTML5 + CSS3 + Vanilla JavaScript (تُخدم مباشرة من FastAPI Static Files) — صفر تعقيد بناء (Zero-Build) وسهولة النشر في خدمة واحدة.
- **AI Engine:** Google Gemini API (عبر `google-genai` SDK أو HTTP client رسمي) — يدعم العربية والإنجليزية بدقة عالية وإخراج Structured JSON.
- **Rate Limiting:** In-Memory Sliding Window Rate Limiter — مناسب للنسخة الأولية على instance واحد في Render لحماية الرصيد.
- **Hosting & Monitoring:** Render + `/health` endpoint + UptimeRobot/Better Stack (مع تنبيه Telegram/Discord) + PostHog (اختياري في الواجهة).

## 4. خارج النطاق حالياً (Non-Goals / اللي مش هعمله في الـ MVP)
- لا يوجد نظام تسجيل دخول أو حسابات مستخدمين (No Auth).
- لا توجد قاعدة بيانات لحفظ سجل التحليلات السابقة.
- لا يوجد رفع ملفات PDF أو Word (لصق النص فقط).
- لا توجد بوابة دفع أو اشتراكات في النسخة الأولى.

## 5. Architecture & Data Flow Diagram

```mermaid
flowchart LR
    U[User Browser] -->|1. POST /api/analyze| API[FastAPI Backend]
    API -->|2. Pydantic Validation| VAL{Valid 30..6000 chars?}
    VAL -- No --> E400[400 / 422 Validation Error]
    VAL -- Yes --> RL[In-Memory Rate Limiter]
    RL -- Exceeded --> E429[429 Too Many Requests]
    RL -- Allowed --> LLM[Gemini API + Untrusted XML Tags]
    LLM -->|Structured JSON| API
    API -->|Sanitized Report| U
    UR[UptimeRobot / Better Stack] -->|GET /health| H["/health -> 200 OK"]
```

## 6. معيار النجاح (Success Criteria)
- يعمل التطبيق محلياً وعلى رابط Production عام على Render.
- يدعم تحليل نصوص عربية وإنجليزية ويرجع تقريراً منظماً في أقل من 10 ثوانٍ.
- يرفض المدخلات الفارغة/القصيرة/الطويلة جداً، ويطبّق Rate Limiting، ويعزل مدخلات المستخدم ضد Prompt Injection.
