"Local model inference."

import os
import time
from typing import Tuple


def split_thinking(reply: str) -> Tuple[str, str, bool]:
    """Split a reply generated with thinking on into (thinking, answer, finished).

    The Qwen 3.5 chat template already opens <think> in the prompt, so the reply is the thinking, then </think>,
    then the answer. A reply that stops before </think> (the output budget ran out while thinking) has no answer:
    the answer is "" so that no parser picks a draft or a format example out of the unfinished thinking.
    """
    text = reply.strip()
    if text.startswith("<think>"):
        text = text[len("<think>"):]
    thinking, closed, answer = text.partition("</think>")
    if not closed:
        return text.strip(), "", False
    return thinking.strip(), answer.strip(), True


class InferenceService:


    def __init__(self, mode: str = "local", model_config: dict = None):

        self.mode = mode
        self.model = None
        self.tokenizer = None
        self.device = None
        self.model_config = model_config or _model_config
        self.last_call = None

        print(f"[InferenceService] Initialized in '{mode}' mode")
        if self.model_config:
            print(f"[InferenceService] Using model: {self.model_config.get('model_name', 'unknown')}")

    def infer(self, prompt: str, max_tokens: int = 200) -> str:

        if self.mode == "local":
            return self._infer_local(prompt, max_tokens)
        elif self.mode == "api":
            return self._infer_api(prompt, max_tokens)
        else:
            raise ValueError(f"Unknown mode: {self.mode}")

    def infer_no_thinking(self, prompt: str, max_tokens: int = 200) -> str:


        if self.mode == "local":
            return self._infer_local(prompt, max_tokens, enable_thinking=False)
        return self.infer(prompt, max_tokens)

    def _load_local_model(self) -> Tuple:

        if self.model is not None:
            return self.model, self.tokenizer, self.device

        if not self.model_config:
            raise RuntimeError("[InferenceService] No model config set. Call set_model_config() first.")


        model_name = self.model_config.get('model_name', 'unknown')
        model_id = self.model_config.get('model_id', '')
        local_path = self.model_config.get('local_path', None)

        print(f"[InferenceService] Loading model: {model_name}")

        try:
            from model.model_config import get_device

            self.device = get_device()


            if 'Qwen' in model_id or 'qwen' in model_id.lower():
                from model.model_config_qwen import load_qwen_model
                self.model, self.tokenizer = load_qwen_model(device=self.device, quantize_8bit=False)
                print("[InferenceService] Qwen model loaded successfully")
            elif 'DeepSeek' in model_id or 'deepseek' in model_id.lower():
                from model.model_config import load_deepseek_model
                self.model, self.tokenizer = load_deepseek_model(device=self.device, quantize_8bit=True)
                print("[InferenceService] DeepSeek model loaded successfully")
            else:
                raise ValueError(f"Unknown model type: {model_id}")

            return self.model, self.tokenizer, self.device
        except Exception as e:
            print(f"[InferenceService] Failed to load local model: {e}")
            raise

    def _auto_download_model(self):

        import subprocess
        from pathlib import Path

        if not self.model_config:
            raise RuntimeError("[InferenceService] No model config set for download.")

        model_id = self.model_config.get("model_id", "")
        local_dir = self.model_config.get("local_path")

        if not local_dir:
            raise ValueError("[InferenceService] No local_path in model config")
        local_dir.parent.mkdir(parents=True, exist_ok=True)

        print(f"\n{'='*80}")
        print("[Auto-Download] Model not found - attempting to download...")
        print(f"{'='*80}\n")

        methods = [
            ("huggingface-cli", self._download_with_cli),
            ("huggingface_hub snapshot_download", self._download_with_python),
        ]

        for method_name, method_func in methods:
            try:
                print(f"[Download] Trying method: {method_name}")
                if method_func(model_id, str(local_dir)):
                    return
            except Exception as e:
                print(f"[Download] {method_name} failed: {e}")


        print(f"\n{'='*80}")
        print("[Download] Failed - model download unsuccessful")
        print(f"{'='*80}\n")
        print("SOLUTION: Please download the model manually:")
        print(f"  Command: python download_model_direct.py")
        print(f"  Or: python model/download_model.py")
        print(f"\nAlternatively in future, set API key for cloud inference")
        raise RuntimeError("Model download failed. See solutions above.")

    def _download_with_cli(self, model_id, local_dir):

        import subprocess
        cmd = [
            "huggingface-cli",
            "download",
            model_id,
            "--local-dir", local_dir,
            "--local-dir-use-symlinks=False",
            "--resume-download"
        ]
        result = subprocess.run(cmd, capture_output=True)
        return result.returncode == 0

    def _download_with_python(self, model_id, local_dir):

        try:
            from huggingface_hub import snapshot_download
            snapshot_download(
                repo_id=model_id,
                local_dir=local_dir,
                local_dir_use_symlinks=False,
                resume_download=True
            )
            return True
        except Exception as e:
            print(f"[Download] Python method error: {e}")
            return False

    def _infer_local(self, prompt: str, max_tokens: int = 200, enable_thinking: bool = True) -> str:


        import torch
        self.last_call = None

        model, tokenizer, device = self._load_local_model()


        model.eval()

        try:

            model_id = self.model_config.get('model_id', '')
            if hasattr(tokenizer, 'apply_chat_template'):
                messages = [{"role": "user", "content": prompt}]
                template_kwargs = {"tokenize": False, "add_generation_prompt": True}
                if not enable_thinking:
                    template_kwargs["enable_thinking"] = False
                try:
                    formatted_prompt = tokenizer.apply_chat_template(messages, **template_kwargs)
                except TypeError:

                    template_kwargs.pop("enable_thinking", None)
                    formatted_prompt = tokenizer.apply_chat_template(messages, **template_kwargs)
            else:

                formatted_prompt = prompt


            inputs = tokenizer(
                formatted_prompt,
                return_tensors="pt",
                truncation=False,
                add_special_tokens=not hasattr(tokenizer, "apply_chat_template")
            )
            input_length = inputs['input_ids'].shape[1]
            context_length = int(self.model_config.get("context_length", 2048))
            available = context_length - input_length
            if available <= 0:
                raise ValueError("The complete prompt exceeds the configured context length; "
                                 "use a larger context or split the input explicitly")
            max_tokens = min(max_tokens, available)
            inputs = inputs.to(device)

            is_qwen = 'Qwen' in model_id or 'qwen' in model_id.lower()


            with torch.no_grad():
                generate_kwargs = {
                    'input_ids': inputs['input_ids'],
                    'attention_mask': inputs.get('attention_mask', None),
                    'max_new_tokens': max_tokens,
                    'pad_token_id': tokenizer.pad_token_id
                }

                if is_qwen:

                    generate_kwargs['do_sample'] = True
                    generate_kwargs['temperature'] = 0.5
                    generate_kwargs['top_p'] = 0.95
                    generate_kwargs['top_k'] = 50
                else:
                    generate_kwargs['do_sample'] = True
                    generate_kwargs['temperature'] = 0.5
                    generate_kwargs['top_p'] = 0.95
                    generate_kwargs['top_k'] = 50
                    generate_kwargs['eos_token_id'] = tokenizer.eos_token_id

                started = time.perf_counter()
                outputs = model.generate(**generate_kwargs)
                seconds = time.perf_counter() - started


            generated_token_ids = outputs[0][input_length:]
            self.last_call = {"input_tokens": int(input_length), "output_tokens": int(len(generated_token_ids)),
                              "seconds": round(seconds, 3)}
            response = tokenizer.decode(
                generated_token_ids,
                skip_special_tokens=True
            ).strip()


            if is_qwen and enable_thinking:
                # Return only the answer; keep the thinking, and whether it finished, in the call record.
                thinking, response, finished = split_thinking(response)
                self.last_call.update(thinking=thinking, thinking_finished=finished)
            else:
                import re as _re
                response = _re.sub(r'<think>[\s\S]*?</think>', '', response, flags=_re.DOTALL).strip()

            return response
        except Exception as e:
            print(f"[InferenceService] Local inference failed: {e}")
            raise

    def _infer_api(self, prompt: str, max_tokens: int = 200) -> str:


        raise NotImplementedError(
            "API mode not implemented. Edit _infer_api() method to add your API provider."
        )


_inference_service = None
_model_config = None


def set_model_config(model_config: dict):

    global _model_config, _inference_service
    _model_config = model_config
    _inference_service = None
    print(f"[InferenceService] Model config set: {model_config.get('model_name', 'unknown')}")


def get_inference_service(mode: str = "local") -> InferenceService:

    global _inference_service
    if _inference_service is None:
        _inference_service = InferenceService(mode=mode, model_config=_model_config)
    return _inference_service


def set_inference_mode(mode: str):

    global _inference_service
    _inference_service = InferenceService(mode=mode)
    print(f"[InferenceService] Mode switched to '{mode}'")


__all__ = ['InferenceService', 'get_inference_service', 'set_inference_mode', 'set_model_config']
