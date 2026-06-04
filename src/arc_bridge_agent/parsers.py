from __future__ import annotations

from pathlib import Path

from arc_bridge_agent.config import AppConfig
from arc_bridge_agent.schemas import DocumentType, ExtractedField, ParsedDocument


class LlamaParseDocumentParser:
    parser_name = "llama_parse"
    parser_version = "0.6"

    def __init__(self, config: AppConfig):
        self.config = config

    def parse_document(self, path: str | Path, document_type: DocumentType | str) -> ParsedDocument:
        from llama_parse import LlamaParse

        normalized_type = DocumentType(document_type)
        parser = LlamaParse(
            api_key=self.config.llama_cloud_api_key,
            result_type="text",
            verbose=False,
            show_progress=False,
        )
        documents = parser.load_data(str(path))
        text = "\n".join(getattr(doc, "text", "") for doc in documents)
        fields = self._extract_simple_fields(text, normalized_type, document_id=Path(path).stem)
        return ParsedDocument(
            document_id=Path(path).stem,
            document_type=normalized_type,
            fields=fields,
            raw_text_ref=f"llama_parse:{Path(path).name}",
        )

    def _extract_simple_fields(
        self,
        text: str,
        document_type: DocumentType,
        *,
        document_id: str,
    ) -> list[ExtractedField]:
        fields: list[ExtractedField] = []
        label_map = {
            "Name": "full_name",
            "Passport Name": "full_name",
            "Visa Type": "visa_type",
            "Employer": "employer_name",
            "School": "school_name",
        }
        for line in text.splitlines():
            if ":" not in line:
                continue
            label, value = [part.strip() for part in line.split(":", 1)]
            field_name = label_map.get(label)
            if field_name and value:
                fields.append(
                    ExtractedField(
                        document_id=document_id,
                        document_type=document_type,
                        field_name=field_name,
                        value=value,
                        confidence=0.75,
                        evidence_ref=f"{document_id}:{field_name}",
                    )
                )
        return fields
