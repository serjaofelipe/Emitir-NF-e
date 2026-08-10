import signxml
from lxml import etree

def sign_nfe_xml(xml_str: str, cert_pem: bytes, key_pem: bytes) -> str:
    try:
        parser = etree.XMLParser(remove_blank_text=True)
        root = etree.fromstring(xml_str.encode('utf-8'), parser)
        
        NSMAP = {'nfe': 'http://www.portalfiscal.inf.br/nfe'}
        infNFe = root.find('.//nfe:infNFe', namespaces=NSMAP)
        
        if infNFe is None:
            raise ValueError("Elemento <infNFe> não encontrado no XML.")
        
        reference_uri = infNFe.get("Id")
        if not reference_uri:
            raise ValueError("Atributo 'Id' não encontrado em <infNFe>.")

        signer = signxml.XMLSigner(
            method=signxml.methods.enveloped,
            signature_algorithm='rsa-sha256',
            digest_algorithm='sha256',
            c14n_algorithm='http://www.w3.org/TR/2001/REC-xml-c14n-20010315'
        )
        
        signed_root = signer.sign(
            root, 
            key=key_pem, 
            cert=cert_pem,
            reference_uri=reference_uri
        )
        
        return etree.tostring(signed_root, encoding='utf-8').decode('utf-8')
    except Exception as e:
        raise ValueError(f"Erro ao assinar XML: {str(e)}")
