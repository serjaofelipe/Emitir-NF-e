import os
from lxml import etree

def validate_nfe_xml(xml_str: str, xsd_path: str = None) -> list[str]:
    if not xsd_path:
        # __file__ is /app/app/services/xsd_validator.py
        # os.path.dirname(__file__) is /app/app/services
        # os.path.dirname(os.path.dirname(__file__)) is /app/app
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        xsd_path = os.path.join(base_dir, 'xsd', 'nfe_v4.00.xsd')
        
    if not os.path.exists(xsd_path):
        return [f"Arquivo XSD não encontrado em {xsd_path}. Por favor, baixe os schemas oficiais."]
        
    try:
        # We can let lxml handle the relative includes by passing the file path or URI directly
        # instead of reading the string content first.
        schema_root = etree.parse(xsd_path)
        
        schema = etree.XMLSchema(schema_root)
        parser = etree.XMLParser(schema=schema)
        
        try:
            etree.fromstring(xml_str.encode('utf-8'), parser)
            return []
        except etree.XMLSyntaxError as e:
            erros = []
            for error in parser.error_log:
                erros.append(f"Linha {error.line}: {error.message}")
            return erros
            
    except Exception as e:
        return [f"Erro ao validar XML: {str(e)}"]
