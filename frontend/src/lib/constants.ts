import type { KnowledgeTopic, MobileChipItem, PromptCardItem, UiLanguage } from "./types";

export const COMMUNITY_LINKS = {
  website: "https://mlopsmena.com",
  email: "hello@mlopsmena.com",
  telegram: "https://t.me/mlops_mena_assistant_bot",
} as const;

export const KNOWLEDGE_TOPICS: KnowledgeTopic[] = [
  {
    id: "academy",
    labelEn: "Academy & Courses",
    labelAr: "الأكاديمية والكورسات",
    accent: "teal",
    promptEn: "What paid courses does MLOps MENA Academy offer and how much is the FDE course?",
    promptAr: "بكام كورس الـ FDE وطريقة الدفع إزاي؟",
  },
  {
    id: "roadmaps",
    labelEn: "Learning Roadmaps",
    labelAr: "خرائط التعلّم",
    accent: "cyan",
    promptEn: "Which learning roadmaps does MLOps MENA provide and where should a DevOps engineer start?",
    promptAr: "لو أنا شغال DevOps أبدأ بأي roadmap؟",
  },
  {
    id: "clubs",
    labelEn: "Book & Paper Clubs",
    labelAr: "نادي الكتاب والأوراق البحثية",
    accent: "amber",
    promptEn: "Tell me about the MLOps MENA Book Club, Paper Club, and upcoming live sessions.",
    promptAr: "إيه تفاصيل نادي الكتاب ونادي الأوراق البحثية والجلسات المباشرة؟",
  },
  {
    id: "team",
    labelEn: "Team & Policies",
    labelAr: "الفريق والسياسات",
    accent: "violet",
    promptEn: "Who are the six core leaders of MLOps MENA and what is the refund policy?",
    promptAr: "من هم القادة الستة في فريق MLOps MENA وما هي سياسة الاسترداد؟",
  },
];

export const WELCOME_PROMPT_CARDS: PromptCardItem[] = [
  {
    id: "fde-price",
    tag: "مصري",
    tagAccent: "amber",
    dir: "rtl",
    question: "بكام كورس الـ FDE وطريقة الدفع إزاي؟",
    topicId: "academy",
  },
  {
    id: "devops-roadmap",
    tag: "مصري",
    tagAccent: "amber",
    dir: "rtl",
    question: "لو أنا شغال DevOps أبدأ بأي roadmap؟",
    topicId: "roadmaps",
  },
  {
    id: "six-leaders",
    tag: "عربي",
    tagAccent: "cyan",
    dir: "rtl",
    question: "من هم القادة الستة في فريق MLOps MENA؟",
    topicId: "team",
  },
  {
    id: "refund-policy",
    tag: "EN",
    tagAccent: "teal",
    dir: "ltr",
    question: "What is the refund policy for paid courses?",
    topicId: "team",
  },
];

export const MOBILE_QUICK_CHIPS: MobileChipItem[] = [
  {
    id: "m-fde",
    tag: "مصري",
    shortLabel: "سعر كورس FDE؟",
    question: "بكام كورس الـ FDE وطريقة الدفع إزاي؟",
    dir: "rtl",
  },
  {
    id: "m-leaders",
    tag: "عربي",
    shortLabel: "القادة الستة",
    question: "من هم القادة الستة في فريق MLOps MENA؟",
    dir: "rtl",
  },
  {
    id: "m-roadmap",
    tag: "مصري",
    shortLabel: "خريطة DevOps",
    question: "لو أنا شغال DevOps أبدأ بأي roadmap؟",
    dir: "rtl",
  },
  {
    id: "m-refund",
    tag: "EN",
    shortLabel: "Refund policy?",
    question: "What is the refund policy for paid courses?",
    dir: "ltr",
  },
];

export const FOLLOW_UP_CHIPS = {
  en: [
    { label: "Upcoming live sessions?", question: "What upcoming live sessions are scheduled right now?", dir: "ltr" as const },
    { label: "هل في خصم أو سياسة استرداد؟", question: "ما هي سياسة الاسترداد للدورات المدفوعة؟", dir: "rtl" as const },
  ],
  ar: [
    { label: "الجلسات المباشرة القادمة؟", question: "ما هي الجلسات المباشرة القادمة حالياً؟", dir: "rtl" as const },
    { label: "سياسة الاسترداد للكورسات", question: "ما هي سياسة الاسترداد للدورات المدفوعة؟", dir: "rtl" as const },
  ],
};

export const UI_COPY: Record<
  UiLanguage,
  {
    appTitle: string;
    noLlmAppTitle: string;
    communitySub: string;
    newChat: string;
    topicsHeading: string;
    onlineLabel: string;
    checkingLabel: string;
    reconnectingLabel: string;
    chunksSuffix: string;
    chunksIndexedSuffix: string;
    groundedBadge: string;
    telegramBot: string;
    eyebrow: string;
    noLlmEyebrow: string;
    heroPrefix: string;
    heroHighlight: string;
    heroSubtitle: string;
    noLlmHeroSubtitle: string;
    inputPlaceholder: string;
    send: string;
    searchingAr: string;
    searchingEn: string;
    copy: string;
    copied: string;
    switchLangLabel: string;
    toggleThemeLabel: string;
    toggleSidebarLabel: string;
    closeMenuLabel: string;
    footerBrand: string;
    networkErrorAr: string;
    networkErrorEn: string;
  }
> = {
  en: {
    appTitle: "MLOps MENA Assistant",
    noLlmAppTitle: "MLOps MENA Assistant · No-LLM",
    communitySub: "COMMUNITY",
    newChat: "New Chat",
    topicsHeading: "KNOWLEDGE TOPICS",
    onlineLabel: "Online",
    checkingLabel: "Connecting...",
    reconnectingLabel: "Reconnecting...",
    chunksSuffix: "chunks",
    chunksIndexedSuffix: "chunks indexed",
    groundedBadge: "Grounded RAG · Exact Citations",
    telegramBot: "Telegram Bot",
    eyebrow: "MLOPS MENA ASSISTANT",
    noLlmEyebrow: "NO-LLM EDITION · BM25 + TF-IDF",
    heroPrefix: "Ask the MLOps MENA ",
    heroHighlight: "Knowledge Base",
    heroSubtitle:
      "Ask in English, MSA Arabic, or Egyptian Arabic — every answer is strictly grounded in our community docs with exact section & page citations.",
    noLlmHeroSubtitle:
      "Ask in English, MSA Arabic, or Egyptian Arabic — instant extractive answers powered purely by BM25 + TF-IDF with zero LLM calls and exact section & page citations.",
    inputPlaceholder: "Ask in EN or AR… / اسأل بالعربي أو المصري…",
    send: "Send",
    searchingAr: "جاري البحث في قاعدة المعرفة...",
    searchingEn: "Searching MLOps MENA knowledge base...",
    copy: "Copy",
    copied: "Copied ✓",
    switchLangLabel: "العربية",
    toggleThemeLabel: "Toggle light/dark theme",
    toggleSidebarLabel: "Toggle sidebar",
    closeMenuLabel: "Close menu",
    footerBrand: "MLOps MENA Community × GDG Assiut",
    networkErrorAr: "تعذّر الاتصال بالسيرفر حالياً، حاول مرة تانية بعد لحظات.",
    networkErrorEn: "Could not reach the server right now. Please try again in a moment.",
  },
  ar: {
    appTitle: "مساعد مجتمع MLOps MENA",
    noLlmAppTitle: "مساعد MLOps MENA · بدون LLM",
    communitySub: "COMMUNITY",
    newChat: "محادثة جديدة",
    topicsHeading: "موضوعات المعرفة",
    onlineLabel: "متصل",
    checkingLabel: "جاري الاتصال...",
    reconnectingLabel: "إعادة الاتصال...",
    chunksSuffix: "مقطع",
    chunksIndexedSuffix: "مقطع مفهرس",
    groundedBadge: "إجابات موثّقة بالمصدر ورقم الصفحة",
    telegramBot: "بوت تليجرام",
    eyebrow: "مساعد مجتمع MLOPS MENA",
    noLlmEyebrow: "نسخة بدون LLM · بحث BM25 + TF-IDF",
    heroPrefix: "اسأل قاعدة معرفة ",
    heroHighlight: "MLOps MENA",
    heroSubtitle:
      "اسأل بالعربي (فصحى أو مصري) أو بالإنجليزي عن المجتمع، الأكاديمية، الكورسات، خرائط التعلّم، أو الفريق — كل إجابة موثّقة بالقسم ورقم الصفحة.",
    noLlmHeroSubtitle:
      "اسأل بالعربي (فصحى أو مصري) أو بالإنجليزي — إجابات فورية مستخرجة مباشرةً بـ BM25 + TF-IDF بدون أي نموذج لغوي وبالمصدر ورقم الصفحة.",
    inputPlaceholder: "اسأل بالعربي أو المصري أو الإنجليزي...",
    send: "إرسال",
    searchingAr: "جاري البحث في قاعدة المعرفة...",
    searchingEn: "Searching MLOps MENA knowledge base...",
    copy: "نسخ",
    copied: "تم النسخ ✓",
    switchLangLabel: "English",
    toggleThemeLabel: "تبديل الوضع الفاتح والداكن",
    toggleSidebarLabel: "إظهار أو إخفاء القائمة",
    closeMenuLabel: "إغلاق القائمة",
    footerBrand: "MLOps MENA Community × GDG Assiut",
    networkErrorAr: "تعذّر الاتصال بالسيرفر حالياً، حاول مرة تانية بعد لحظات.",
    networkErrorEn: "Could not reach the server right now. Please try again in a moment.",
  },
};
