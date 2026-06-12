import xml.etree.ElementTree as ET

class JSONToXMLTransformer:
    @staticmethod
    def transform(root_tag: str, data: dict) -> str:
        """
        Transforms a python dictionary to a clean, well-formatted XML string.
        Uses Python's built-in ElementTree library.
        """
        root = ET.Element(root_tag)
        
        def build_xml(parent, d):
            if isinstance(d, dict):
                for k, v in d.items():
                    # Clean up keys to ensure valid XML tags
                    tag = str(k).replace(" ", "_").replace("-", "_")
                    child = ET.SubElement(parent, tag)
                    build_xml(child, v)
            elif isinstance(d, list):
                for item in d:
                    child = ET.SubElement(parent, "item")
                    build_xml(child, item)
            else:
                if d is not None:
                    parent.text = str(d)
                else:
                    parent.text = ""

        build_xml(root, data)
        # Generate raw string
        raw_xml = ET.tostring(root, encoding='utf-8', method='xml')
        # Format as string with xml declaration
        return '<?xml version="1.0" encoding="UTF-8"?>\n' + raw_xml.decode('utf-8')
