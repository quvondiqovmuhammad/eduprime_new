import os
import docx
import json
import random
from google import genai

def parse_word_with_gemini(file_stream):
    api_keys = [
        os.getenv('GEMINI_API_KEY_1'),
        os.getenv('GEMINI_API_KEY_2'),
        os.getenv('GEMINI_API_KEY_3')
    ]
    # Filter out any None values in case a key is missing
    api_keys = [key for key in api_keys if key]
    
    if not api_keys:
        print("Error: No Gemini API keys found in environment variables.")
        return None
        
    try:
        # 1. Extract text from Word
        doc = docx.Document(file_stream)
        full_text = [para.text for para in doc.paragraphs if para.text.strip()]
        text_content = '\n'.join(full_text)
        
        # 2. Key Rotation
        current_key = random.choice(api_keys)
        
        # 3. Call Gemini using the NEW genai SDK
        client = genai.Client(api_key=current_key)
        
        prompt = f"""
        Siz DTM testlarini tahlil qiluvchi aqlli tizimsiz. 
        Quyidagi matndan test savollari va javob variantlarini ajratib oling.
        Rasmlarni inkor qiling. Faqatgina to'g'ri shakllantirilgan JSON formatida qaytaring. 
        Hech qanday qo'shimcha so'z yoki markdown yozmang.
        Agar to'g'ri javob belgilanmagan bo'lsa, 'a' ni to'g'ri javob sifatida oling.
        
        ENG MUHIM QOIDA (FORMULALAR VA JSON UCHUN):
        Matn ichidagi barcha matematik ifodalarni, kasrlarni, darajalarni va fizika belgilarini avtomatik ravishda LaTeX formatiga o'giring va $ belgilari orasiga oling.
        DIQQAT: Siz qaytaradigan javob qat'iy JSON bo'lganligi sababli, LaTeX kodidagi barcha teskari chiziq ('backslash' \\) belgilari JSON standartiga mos kelishi uchun IKKITA qilib yozilishi SHART! 
        
        Masalan:
        - Noto'g'ri: "$\\sin(30^\\circ) = \\frac{{1}}{{2}}$"
        - To'g'ri: "$\\\\sin(30^\\\\circ) = \\\\frac{{1}}{{2}}$"
        
        - Noto'g'ri: "$\\sqrt{{3}}$"
        - To'g'ri: "$\\\\sqrt{{3}}$"
        
        Format namunasi:
        [
          {{
            "question": "Savol matni",
            "a": "A varianti",
            "b": "B varianti",
            "c": "C varianti",
            "d": "D varianti",
            "correct": "a"
          }}
        ]
        
        Matn:
        {text_content}
        """
        
        # Use gemini-2.0-flash depending on the new API defaults
        response = client.models.generate_content(
            model='gemini-flash-lite-latest', 
            contents=prompt
        )
        
        result_text = response.text.strip()
        
        # Clean formatting
        if result_text.startswith("```json"):
            result_text = result_text[7:-3].strip()
        elif result_text.startswith("```"):
            result_text = result_text[3:-3].strip()
            
        return json.loads(result_text)
    except Exception as e:
        print(f"AI Parsing Error: {e}")
        return None