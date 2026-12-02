(function () {
  const inputEl = document.getElementById("contract-input");
  const providerSelect = document.getElementById("provider-select");
  const modelSelect = document.getElementById("model-select");
  const apiKeyInput = document.getElementById("api-key-input");
  const apiKeyLabel = document.getElementById("api-key-label");
  const providerHint = document.getElementById("provider-hint");
  const toggleKeyVisBtn = document.getElementById("toggle-key-vis");
  const clearKeyBtn = document.getElementById("clear-key-btn");
  const roleSelect = document.getElementById("role-select");
  const counterEl = document.getElementById("char-counter");
  const analyzeBtn = document.getElementById("analyze-btn");
  const errorBanner = document.getElementById("error-banner");
  const resultsSection = document.getElementById("results-section");
  const summaryText = document.getElementById("summary-text");
  const langBadge = document.getElementById("lang-badge");
  const flagsList = document.getElementById("flags-list");
  const questionsList = document.getElementById("questions-list");
  const replyDraft = document.getElementById("reply-draft");
  const copyQuestionsBtn = document.getElementById("copy-questions-btn");
  const copyReplyBtn = document.getElementById("copy-reply-btn");

  const PROVIDER_MODELS = {
    groq: [
      { id: "openai/gpt-oss-120b", name: "GPT-OSS 120B (مجاني وموصى به)" },
      { id: "qwen/qwen3.8-27b", name: "Qwen 3.8 27B (ممتاز للعربي)" },
      { id: "openai/gpt-oss-20b", name: "GPT-OSS 20B (فائق السرعة)" },
    ],
    gemini: [
      { id: "gemini-2.5-flash", name: "gemini-2.5-flash (سريع وموصى به)" },
      { id: "gemini-2.5-pro", name: "gemini-2.5-pro (تحليل أعمق)" },
    ],
    openrouter: [
      { id: "google/gemma-4-31b-it:free", name: "Google Gemma 4 31B (Free)" },
      { id: "google/gemma-4-26b-a4b-it:free", name: "Google Gemma 4 26B (Free)" },
      { id: "nvidia/nemotron-3.5-lightning:free", name: "NVIDIA Nemotron 3.5 Lightning (Free)" },
    ],
  };

  const PROVIDER_META = {
    groq: {
      label: "Groq API Key:",
      placeholder: "gsk_... (مجاني من console.groq.com/keys)",
      hint: "مفتاح Groq مجاني وسريع جداً. يُحفظ في sessionStorage للجلسة الحالية فقط ولا يُخزن على السيرفر.",
    },
    gemini: {
      label: "Gemini API Key:",
      placeholder: "AIza... (مجاني من aistudio.google.com/apikey)",
      hint: "مفتاح Gemini مجاني من Google AI Studio. يُحفظ في sessionStorage للجلسة الحالية فقط ولا يُخزن على السيرفر.",
    },
    openrouter: {
      label: "OpenRouter API Key:",
      placeholder: "sk-or-v1-... (مجاني من openrouter.ai/keys)",
      hint: "يدعم عشرات الموديلات المجانية (:free) عبر openrouter.ai. يُحفظ في sessionStorage فقط ولا يُخزن على السيرفر.",
    },
  };

  const SAMPLES = {
    ar:
      "مطلوب مطور ويب لبناء متجر إلكتروني كامل مع لوحة تحكم وتطبيق متجاوب خلال 10 أيام. " +
      "يشترط الالتزام بتعديلات غير محدودة حتى الرضا التام للعميل، ويتم صرف المستحقات كاملة بعد الإطلاق التجريبي بـ 30 يوماً. " +
      "أي ميزات إضافية قد تُطلب أثناء التنفيذ تُعد ضمن نفس الاتفاق بدون تكلفة إضافية.",
    en:
      "Looking for a full-stack developer to build our SaaS dashboard and landing page in 2 weeks for a fixed $400 budget. " +
      "Freelancer must provide a free sample prototype before contract award and agrees to unlimited revisions until final approval. " +
      "Payment is contingent upon end-client sign-off. All source code and prior reusable templates become exclusive client IP.",
  };

  let lastQuestions = [];

  function keyStorageName(provider) {
    return `scopeguard_byok_${provider}`;
  }

  function populateModels() {
    const provider = providerSelect.value;
    const list = PROVIDER_MODELS[provider] || [];
    modelSelect.replaceChildren();
    list.forEach((m) => {
      const opt = document.createElement("option");
      opt.value = m.id;
      opt.textContent = m.name;
      modelSelect.appendChild(opt);
    });
  }

  function syncProviderUI() {
    const provider = providerSelect.value;
    populateModels();
    apiKeyInput.value = sessionStorage.getItem(keyStorageName(provider)) || "";
    const meta = PROVIDER_META[provider] || PROVIDER_META.gemini;
    apiKeyLabel.textContent = meta.label;
    apiKeyInput.placeholder = meta.placeholder;
    providerHint.textContent = meta.hint;
  }

  async function loadOpenRouterModels() {
    try {
      const res = await fetch("/api/openrouter-models");
      if (!res.ok) return;
      const body = await res.json();
      if (Array.isArray(body.models) && body.models.length > 0) {
        PROVIDER_MODELS.openrouter = body.models;
        if (providerSelect.value === "openrouter") {
          populateModels();
        }
      }
    } catch {
      // Keep built-in fallback list
    }
  }

  function updateCounter() {
    const len = inputEl.value.trim().length;
    counterEl.textContent = `${len} / 6000 حرف`;
  }

  function showError(msg) {
    errorBanner.textContent = msg;
    errorBanner.hidden = false;
  }

  function hideError() {
    errorBanner.hidden = true;
    errorBanner.textContent = "";
  }

  async function copyText(text, btn, originalLabel) {
    try {
      await navigator.clipboard.writeText(text);
    } catch {
      const ta = document.createElement("textarea");
      ta.value = text;
      document.body.appendChild(ta);
      ta.select();
      document.execCommand("copy");
      document.body.removeChild(ta);
    }
    btn.textContent = "تم النسخ";
    setTimeout(() => {
      btn.textContent = originalLabel;
    }, 1500);
  }

  function renderReport(data) {
    const isEnglish = data.detected_language === "en";
    resultsSection.dir = isEnglish ? "ltr" : "rtl";

    summaryText.textContent = data.summary;
    langBadge.textContent = `LANG: ${data.detected_language.toUpperCase()}`;

    flagsList.replaceChildren();
    if (!data.red_flags || data.red_flags.length === 0) {
      const empty = document.createElement("p");
      empty.className = "summary-text";
      empty.textContent = isEnglish
        ? "No major red flags detected in this text."
        : "لم يتم رصد مخاطر واضحة في النص المدخل.";
      flagsList.appendChild(empty);
    } else {
      data.red_flags.forEach((flag) => {
        const card = document.createElement("div");
        card.className = "flag-card";

        const top = document.createElement("div");
        top.className = "flag-top";

        const title = document.createElement("span");
        title.className = "flag-title";
        title.textContent = flag.title;

        const sev = document.createElement("span");
        sev.className = `severity severity-${flag.severity}`;
        sev.textContent = flag.severity;

        top.append(title, sev);

        const excerpt = document.createElement("div");
        excerpt.className = "flag-excerpt";
        excerpt.textContent = `"${flag.clause_excerpt}"`;

        const exp = document.createElement("p");
        exp.className = "flag-explanation";
        exp.textContent = flag.explanation;

        card.append(top, excerpt, exp);
        flagsList.appendChild(card);
      });
    }

    questionsList.replaceChildren();
    lastQuestions = data.clarifying_questions || [];
    lastQuestions.forEach((q) => {
      const li = document.createElement("li");
      li.textContent = q;
      questionsList.appendChild(li);
    });

    replyDraft.textContent = data.reply_draft;
    resultsSection.hidden = false;
  }

  async function handleAnalyze() {
    hideError();
    const cleaned = inputEl.value.trim();
    if (cleaned.length < 30) {
      showError("يرجى إدخال 30 حرفاً على الأقل ليتمكن النظام من تحليل العقد بدقة.");
      return;
    }

    const provider = providerSelect.value;
    const userKey = apiKeyInput.value.trim();
    if (userKey) {
      sessionStorage.setItem(keyStorageName(provider), userKey);
    }

    analyzeBtn.disabled = true;
    analyzeBtn.textContent = "جاري التحليل...";

    const headers = { "Content-Type": "application/json" };
    if (userKey) {
      headers["X-Api-Key"] = userKey;
    }

    try {
      const res = await fetch("/api/analyze", {
        method: "POST",
        headers,
        body: JSON.stringify({
          text: cleaned,
          role: roleSelect.value,
          provider,
          model: modelSelect.value || null,
        }),
      });

      const body = await res.json().catch(() => ({}));
      if (!res.ok) {
        const msg = Array.isArray(body.detail)
          ? "يرجى التحقق من صحة النص المدخل (بين 30 و 6000 حرف)."
          : body.detail || "تعذر إتمام التحليل حالياً. حاول مرة أخرى.";
        showError(msg);
        return;
      }
      renderReport(body);
    } catch {
      showError("تعذر الاتصال بالسيرفر. تأكد من تشغيل الخدمة.");
    } finally {
      analyzeBtn.disabled = false;
      analyzeBtn.textContent = "تحليل المخاطر";
    }
  }

  providerSelect.addEventListener("change", syncProviderUI);

  apiKeyInput.addEventListener("input", () => {
    const provider = providerSelect.value;
    const val = apiKeyInput.value.trim();
    if (val) {
      sessionStorage.setItem(keyStorageName(provider), val);
    } else {
      sessionStorage.removeItem(keyStorageName(provider));
    }
  });

  toggleKeyVisBtn.addEventListener("click", () => {
    const hidden = apiKeyInput.type === "password";
    apiKeyInput.type = hidden ? "text" : "password";
    toggleKeyVisBtn.textContent = hidden ? "إخفاء" : "إظهار";
  });

  clearKeyBtn.addEventListener("click", () => {
    apiKeyInput.value = "";
    sessionStorage.removeItem(keyStorageName(providerSelect.value));
  });

  document.getElementById("sample-ar").addEventListener("click", () => {
    inputEl.value = SAMPLES.ar;
    updateCounter();
    hideError();
  });

  document.getElementById("sample-en").addEventListener("click", () => {
    inputEl.value = SAMPLES.en;
    updateCounter();
    hideError();
  });

  inputEl.addEventListener("input", updateCounter);
  analyzeBtn.addEventListener("click", handleAnalyze);

  copyQuestionsBtn.addEventListener("click", () => {
    if (lastQuestions.length) {
      copyText(lastQuestions.map((q, i) => `${i + 1}. ${q}`).join("\n"), copyQuestionsBtn, "نسخ الأسئلة");
    }
  });

  copyReplyBtn.addEventListener("click", () => {
    if (replyDraft.textContent) {
      copyText(replyDraft.textContent, copyReplyBtn, "نسخ الرد");
    }
  });

  syncProviderUI();
  loadOpenRouterModels();
  updateCounter();
})();
