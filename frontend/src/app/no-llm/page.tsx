import type { Metadata } from "next";
import { ChatApp } from "@/components/ChatApp";

export const metadata: Metadata = {
  title: "MLOps MENA Assistant · No-LLM (BM25 + TF-IDF)",
  description:
    "Bilingual (AR/EN) instant extractive search assistant for MLOps MENA powered purely by classic BM25 + TF-IDF with zero LLM calls and exact section & page citations.",
  openGraph: {
    title: "MLOps MENA Assistant · No-LLM (BM25 + TF-IDF)",
    description:
      "Classic BM25 + TF-IDF extractive assistant with zero LLM calls, zero API keys, and exact section & page citations.",
    url: "/no-llm",
    images: ["/og-image.jpg"],
  },
  twitter: {
    card: "summary_large_image",
    title: "MLOps MENA Assistant · No-LLM (BM25 + TF-IDF)",
    description:
      "Classic BM25 + TF-IDF extractive assistant with zero LLM calls, zero API keys, and exact section & page citations.",
    images: ["/og-image.jpg"],
  },
};

export default function NoLlmPage() {
  return <ChatApp mode="no-llm" />;
}
