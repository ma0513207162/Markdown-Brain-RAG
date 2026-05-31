---
title: 测试笔记
tags: [python, chromadb, rag]
---

# 欢迎

这是一篇用于测试 **Markdown-Brain-RAG** 数据入库流程的示例笔记。

## 什么是 RAG？

RAG（Retrieval-Augmented Generation）是一种结合检索与生成的 AI 架构。

### 核心流程

1. 用户提出一个问题
2. 系统从知识库中检索相关文档片段
3. 将检索到的上下文和问题一起喂给大语言模型
4. 模型基于检索到的上下文生成更准确的回答

## ChromaDB 简介

ChromaDB 是一个开源的向量数据库，专门为 AI 应用设计。
它支持多种距离度量（如余弦相似度、L2 距离），
并且提供了简单易用的 Python API。

## DeepSeek API

DeepSeek 提供了 OpenAI 兼容的 API 接口，可以无缝替换。
我们可以使用 `deepseek-embedding` 模型来进行文本向量化，
使用 `deepseek-chat` 模型来进行流式对话生成。
