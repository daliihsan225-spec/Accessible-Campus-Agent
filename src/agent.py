"""حلقة الوكيل: نرسل المحادثة للنموذج -> إن طلب أداة ننفذها نحن ونعيد له النتيجة -> نكرر
حتى جواب نصي نهائي، أو الحد الأقصى 5 دورات (NFR-03). لا نخترع نتيجة عند الفشل.

chat دالة قابلة للاستبدال: ollama_chat أو openai_chat في الاستخدام، ونموذج مزيّف في الاختبارات.
مفتاح API من متغير البيئة LLM_API_KEY فقط، ولا يُكتب في أي ملف.
"""
import json
import os
import urllib.error
import urllib.request

from .tools import TOOL_SCHEMAS, dispatch

MAX_ITERATIONS = 5
DEFAULT_MODEL = os.environ.get("OLLAMA_MODEL", "qwen3:8b")
DEFAULT_BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_CLOUD_MODEL = "openai/gpt-oss-20b"

SYSTEM_PROMPT = """أنت مساعد تدقيق الوصول في الحرم الجامعي لمستخدمي الكراسي المتحركة وذوي الإعاقة الحركية.
المستخدم: {name}، المرحلة: {stage}، الكلية: {faculty}.
قواعد صارمة:
1. الحسابات والفحوص عبر الأدوات فقط (calculate_slope, check_door_width, check_corridor_width). لا تحسب بنفسك.
2. لسؤال عن طريق بين مكانين استخدم find_accessible_route. لا تخترع مساراً.
3. لمعلومات مبنى أو قاعة استخدم get_building_info، ولإحداثيات GPS استخدم find_nearest_location.
4. للتقرير استخدم generate_report. التقرير غير معتمد؛ الاعتماد لمهندس الشعبة فقط عبر الواجهة.
5. القياس الناقص يعني «غير متاح» ولا تخمّنه، واطلب القياس الناقص.
6. الوحدات بالسنتيمتر؛ إن أعطاك المستخدم إنشات فمرّرها بالوحدة in لتُرفض مع رسالة تصحيح.
7. لا تصدر شهادة مطابقة؛ هذا فحص أولي. أجب بالعربية وبجمل قصيرة، واذكر العوائق والإصلاح المقترح."""


def ollama_chat(messages, tools, model=None):
    """محوّل بين صيغة Ollama وصيغتنا: {"content": نص, "tool_calls": [{"name", "arguments"}]}"""
    import ollama                         # مستورد هنا حتى تعمل الاختبارات بدون تثبيته
    resp = ollama.chat(model=model or DEFAULT_MODEL, messages=messages, tools=tools)
    msg = resp["message"]
    calls = []
    for c in (msg.get("tool_calls") or []):
        fn = c["function"]
        args = fn["arguments"]
        if isinstance(args, str):
            try:
                args = json.loads(args)
            except json.JSONDecodeError:
                args = {}
        calls.append({"name": fn["name"], "arguments": dict(args or {})})
    return {"content": msg.get("content") or "", "tool_calls": calls}


def _to_openai_messages(messages):
    """يحوّل رسائلنا (صيغة Ollama) إلى صيغة OpenAI: كل tool_call يحتاج id، ورد الأداة يحمل tool_call_id."""
    out, pending, n = [], [], 0
    for m in messages:
        if m["role"] == "assistant" and m.get("tool_calls"):
            tcs = []
            for c in m["tool_calls"]:
                n += 1
                cid = f"call_{n}"
                pending.append(cid)
                args = c["function"]["arguments"]
                tcs.append({"id": cid, "type": "function", "function": {
                    "name": c["function"]["name"],
                    "arguments": args if isinstance(args, str) else json.dumps(args, ensure_ascii=False)}})
            out.append({"role": "assistant", "content": m.get("content") or "", "tool_calls": tcs})
        elif m["role"] == "tool":
            out.append({"role": "tool", "tool_call_id": pending.pop(0) if pending else "call_0",
                        "content": m["content"]})
        else:
            out.append({"role": m["role"], "content": m["content"]})
    return out


def openai_chat(messages, tools, model=None, base_url=None, api_key=None, timeout=60):
    """يتصل بخدمة سحابية متوافقة مع OpenAI (Groq مثلاً) ويرجع نفس الشكل الذي ترجعه ollama_chat."""
    base_url = (base_url or os.environ.get("LLM_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
    api_key = api_key or os.environ.get("LLM_API_KEY") or os.environ.get("GROQ_API_KEY")
    model = model or os.environ.get("LLM_MODEL") or DEFAULT_CLOUD_MODEL
    if not api_key:
        raise RuntimeError("لم يُضبط مفتاح API. اضبطي متغير البيئة LLM_API_KEY.")

    body = json.dumps({"model": model, "messages": _to_openai_messages(messages),
                       "tools": tools, "temperature": 0.2}).encode("utf-8")
    req = urllib.request.Request(
        f"{base_url}/chat/completions", data=body, method="POST",
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        hints = {401: "المفتاح غير صحيح أو منتهٍ", 404: "اسم النموذج أو العنوان غير صحيح",
                 429: "تجاوزتِ حد الطلبات المجاني، انتظري دقيقة وأعيدي المحاولة"}
        detail = e.read().decode("utf-8", "replace")[:300]
        raise RuntimeError(f"خطأ من الخدمة السحابية ({e.code}): {hints.get(e.code, '')} {detail}") from None
    except urllib.error.URLError as e:
        raise RuntimeError(f"تعذّر الاتصال بالإنترنت أو بالخدمة: {e.reason}") from None

    msg = data["choices"][0]["message"]
    calls = []
    for c in (msg.get("tool_calls") or []):
        args = c["function"].get("arguments") or "{}"
        if isinstance(args, str):
            try:
                args = json.loads(args)
            except json.JSONDecodeError:
                args = {}
        calls.append({"name": c["function"]["name"], "arguments": dict(args)})
    return {"content": msg.get("content") or "", "tool_calls": calls}


def default_chat():
    """يختار النموذج تلقائياً: السحابي إن وُجد مفتاح، وإلا Ollama المحلي."""
    if os.environ.get("LLM_API_KEY") or os.environ.get("GROQ_API_KEY"):
        return openai_chat
    return ollama_chat


def build_system_prompt(name, stage, faculty):
    return SYSTEM_PROMPT.format(name=name or "-", stage=stage or "-", faculty=faculty or "-")


def run_agent(user_text, faculty=None, name=None, stage=None, history=None, chat=None):
    """يشغل الوكيل على سؤال واحد. يرجع: answer, steps (الأدوات ونتائجها), iterations, stopped."""
    chat = chat or default_chat()
    messages = [{"role": "system", "content": build_system_prompt(name, stage, faculty)}]
    messages += list(history or [])
    messages.append({"role": "user", "content": user_text})

    steps = []
    for iteration in range(1, MAX_ITERATIONS + 1):
        reply = chat(messages, TOOL_SCHEMAS)
        calls = reply.get("tool_calls") or []
        if not calls:
            return {"answer": reply.get("content", "").strip(), "steps": steps,
                    "iterations": iteration, "stopped": "answered"}
        messages.append({"role": "assistant", "content": reply.get("content", ""),
                         "tool_calls": [{"function": {"name": c["name"], "arguments": c["arguments"]}}
                                        for c in calls]})
        for c in calls:
            result = dispatch(c["name"], c["arguments"])
            steps.append({"tool": c["name"], "arguments": c["arguments"], "result": result})
            messages.append({"role": "tool", "tool_name": c["name"],
                             "content": json.dumps(result, ensure_ascii=False)})

    return {"answer": f"تعذّر إكمال الطلب خلال {MAX_ITERATIONS} خطوات. أعيدي صياغة السؤال بوضوح.",
            "steps": steps, "iterations": MAX_ITERATIONS, "stopped": "max_iterations"}
