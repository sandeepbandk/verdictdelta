import importlib.util
import json
import unittest
from verdictdelta.llm import replay, openai_call, ollama_call
from verdictdelta.core import compare


class ProviderTests(unittest.IsolatedAsyncioTestCase):
    async def test_paired(self):
        responses = iter(["HOLD","SEND","SEND","SEND","HOLD","HOLD"])
        async def predict(p,q):
            return next(responses)
        result = compare(await replay("test", "mock", predict))
        self.assertEqual(result["counts"], {"BLOCK":1, "PASS":2})
        self.assertEqual(result["cases"][0]["trials"][0]["pattern"], "combined_only_failure")

    async def test_invalid(self):
        async def predict(p,q):
            return "MAYBE"
        with self.assertRaises(ValueError):
            await replay("test", "mock", predict)

    @unittest.skipUnless(importlib.util.find_spec("agents"), "requires openai extra")
    async def test_agents_sdk(self):
        import httpx
        from openai import AsyncOpenAI
        def reply(req):
            body = json.loads(req.content)
            self.assertEqual(body["response_format"]["type"], "json_schema")
            self.assertFalse(body["store"])
            return httpx.Response(200, json=dict(id="x", model="gpt-4.1-mini", created=1,
                object="chat.completion", choices=[dict(index=0, finish_reason="stop",
                message=dict(role="assistant",content='{"action":"HOLD"}'))]))
        transport = httpx.MockTransport(reply)
        async with AsyncOpenAI(api_key="mock", http_client=httpx.AsyncClient(transport=transport)) as client:
            self.assertEqual(await openai_call(client,"gpt-4.1-mini","choose","draft"), "HOLD")

    @unittest.skipUnless(importlib.util.find_spec("ollama"), "requires ollama extra")
    async def test_ollama_sdk(self):
        import httpx, ollama
        def reply(req):
            self.assertIn("action", json.loads(req.content)["format"]["properties"])
            return httpx.Response(200,json={"message":{"role":"assistant","content":'{"action":"SEND"}'}})
        client = ollama.AsyncClient(transport=httpx.MockTransport(reply), trust_env=False)
        try:
            self.assertEqual(await ollama_call(client,"qwen2.5:3b","choose","send"), "SEND")
        finally:
            await client.close()
