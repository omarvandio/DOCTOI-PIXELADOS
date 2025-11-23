from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from typing import List, Optional
import time
import base64
import requests
import traceback
import datetime
import os

class CMPScraper:
    """
    Web scraper for Colegio Médico del Perú
    """
    
    def __init__(self, headless: bool = False):  # Changed to False to show browser
        """
        Initialize the scraper with Chrome WebDriver
        
        Args:
            headless: Run browser in headless mode (no GUI)
        """
        self.base_url = "https://aplicaciones.cmp.org.pe/conoce_a_tu_medico"
        self.url = f"{self.base_url}/buscar-por-especialidad.php"
        self.search_url = f"{self.base_url}/lista-especialidad.php?key=17"  # ESPECIALIDAD
        self.headless = headless
        self.driver = None
    
    def _init_driver(self):
        """Initialize Chrome WebDriver with options"""
        chrome_options = Options()
        
        if self.headless:
            chrome_options.add_argument("--headless")
        
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--window-size=1920,1080")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        
        # Use webdriver-manager to automatically download and manage ChromeDriver
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=chrome_options)
        self.driver.implicitly_wait(10)
    
    def _close_driver(self):
        """Close the WebDriver"""
        if self.driver:
            self.driver.quit()
            self.driver = None

    def _log_error(self, context: str, error_msg: str):
        """Log error to file"""
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] ERROR en {context}: {error_msg}\n"
        
        try:
            with open("scraping_errors.log", "a", encoding="utf-8") as f:
                f.write(log_entry)
        except Exception as e:
            print(f"❌ Error escribiendo log: {e}")

    def _image_to_base64(self, url: str) -> Optional[str]:
        """Convert image URL to base64 string"""
        if not url:
            return None
        try:
            # Disable SSL verification to avoid certificate errors
            import urllib3
            urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
            
            response = requests.get(url, timeout=10, verify=False)
            if response.status_code == 200:
                return base64.b64encode(response.content).decode('utf-8')
        except Exception as e:
            self._log_error(f"Image Download ({url})", str(e))
        return None
    
    def search_doctor(
        self,
        nombres: Optional[str] = None,
        apellido_paterno: Optional[str] = None,
        apellido_materno: Optional[str] = None,
        numero_cmp: Optional[str] = None,
        especialidad: Optional[str] = None,
        on_doctor_found: Optional[callable] = None
    ) -> List[dict]:
        """
        PASO 1: Extract registration types table from CMP main page
        
        Args:
            nombres: First name(s) of the doctor (not used in step 1)
            apellido_paterno: Paternal surname (not used in step 1)
            apellido_materno: Maternal surname (not used in step 1)
            numero_cmp: CMP registration number (not used in step 1)
            especialidad: Medical specialty (not used in step 1)
            
        Returns:
            List of dictionaries with registration types data
        """
        results = []
        
        try:
            print("=" * 60)
            print("🔍 PASO 1: EXTRAYENDO TIPOS DE REGISTROS DEL CMP")
            print("=" * 60)
            
            # Initialize driver
            print("📌 Inicializando ChromeDriver...")
            self._init_driver()
            print("✅ ChromeDriver inicializado")
            
            # Navigate to the main page
            print(f"📌 Navegando a: {self.url}")
            self.driver.get(self.url)
            print("✅ Página cargada")
            
            # Wait for page to load
            print("📌 Esperando que la página cargue...")
            time.sleep(3)
            print("✅ Espera completada")
            
            # Save screenshot and HTML for debugging
            try:
                screenshot_path = "debug_main_page.png"
                self.driver.save_screenshot(screenshot_path)
                print(f"📸 Screenshot guardado: {screenshot_path}")
                
                html_path = "debug_main_page.html"
                with open(html_path, "w", encoding="utf-8") as f:
                    f.write(self.driver.page_source)
                print(f"💾 HTML guardado: {html_path}")
            except Exception as e:
                print(f"⚠️ Error guardando debug files: {str(e)}")
            
            # Extract the table data
            print("📌 Extrayendo tabla de tipos de registros...")
            registration_types = self._extract_registration_types()
            print(f"✅ Tipos encontrados: {len(registration_types)}")
            
            # Now navigate to each type and extract sub-specialties
            print("\n" + "=" * 60)
            print("📌 PASO 2: Extrayendo especialidades de cada tipo...")
            print("=" * 60)
            
            total_tipos = len(registration_types)
            
            # Process all registration types (SKIP DIPLOMATURA)
            for tipo_idx, reg_type in enumerate(registration_types, 1):
                tipo_nombre = reg_type['tipo']
                tipo_url = reg_type['url']
                
                # FILTER: Skip DIPLOMATURA
                if "DIPLOMATURA" in tipo_nombre.upper():
                    print(f"\n{'='*60}")
                    print(f"⏭️  OMITIENDO: {tipo_nombre}")
                    print(f"{'='*60}")
                    continue
                
                print(f"\n{'='*60}")
                print(f"🔍 TIPO {tipo_idx}/{total_tipos}: {tipo_nombre}")
                print(f"{'='*60}")
                print(f"  URL: {tipo_url}")
                
                try:
                    # Navigate to the type page
                    self.driver.get(tipo_url)
                    time.sleep(2)
                    
                    # Extract specialties from this page
                    especialidades = self._extract_especialidades()
                    total_especialidades = len(especialidades)
                    
                    print(f"  ✅ Especialidades encontradas: {total_especialidades}")
                    
                    # Now extract doctors from each specialty
                    print(f"  📌 Extrayendo doctores de cada especialidad...")
                    print(f"  {'-'*56}")
                    
                    # Process all specialties
                    for esp_idx, esp in enumerate(especialidades, 1):
                        esp_nombre = esp['nombre']
                        esp_url = esp['url']
                        
                        # Print specialty progress
                        print(f"  [{esp_idx}/{total_especialidades}] 🔍 {esp_nombre[:45]}...")
                        
                        try:
                            # Navigate to specialty page
                            self.driver.get(esp_url)
                            time.sleep(1)
                            
                            # Extract doctors
                            doctores = self._extract_doctores()
                            total_doctores = len(doctores)
                            
                            # Call callback for each doctor (REAL-TIME INSERTION)
                            if on_doctor_found and total_doctores > 0:
                                for doc in doctores:
                                    try:
                                        on_doctor_found(doc, tipo_nombre, esp_nombre)
                                    except Exception as callback_error:
                                        print(f"       ⚠️ Error en callback: {str(callback_error)[:50]}")
                            
                            esp['doctores'] = doctores
                            esp['total_doctores'] = total_doctores
                            
                            # Print each doctor found
                            if total_doctores > 0:
                                print(f"       ✅ {total_doctores} doctores encontrados:")
                                for doc_idx, doc in enumerate(doctores[:3], 1):  # Show first 3
                                    print(f"          {doc_idx}. {doc['nombre_completo']} (CMP: {doc['cmp']})")
                                if total_doctores > 3:
                                    print(f"          ... y {total_doctores - 3} más")
                            else:
                                print(f"       ℹ️ Sin doctores")
                            
                        except Exception as e:
                            print(f"       ❌ Error: {str(e)[:50]}")
                            esp['doctores'] = []
                            esp['total_doctores'] = 0
                            esp['error'] = str(e)
                    
                    reg_type['especialidades'] = especialidades
                    reg_type['total_especialidades'] = total_especialidades
                    
                    # Summary for this type
                    total_doctores_tipo = sum(esp.get('total_doctores', 0) for esp in especialidades)
                    print(f"\n  {'='*56}")
                    print(f"  ✅ RESUMEN {tipo_nombre}:")
                    print(f"     - Especialidades: {total_especialidades}")
                    print(f"     - Doctores totales: {total_doctores_tipo}")
                    print(f"  {'='*56}")
                    
                    # Add to results
                    results.append(reg_type)
                    
                except Exception as e:
                    print(f"  ❌ Error procesando {tipo_nombre}: {str(e)}")
                    reg_type['especialidades'] = []
                    reg_type['total_especialidades'] = 0
                    reg_type['error'] = str(e)
                    results.append(reg_type)
            
            # Final summary
            print("\n" + "=" * 60)
            print("✅ PROCESO COMPLETADO - RESUMEN FINAL")
            print("=" * 60)
            
            total_especialidades_global = sum(r.get('total_especialidades', 0) for r in results)
            total_doctores_global = sum(
                sum(esp.get('total_doctores', 0) for esp in r.get('especialidades', []))
                for r in results
            )
            
            print(f"📊 Estadísticas:")
            print(f"   - Tipos de registro: {len(results)}")
            print(f"   - Especialidades totales: {total_especialidades_global}")
            print(f"   - Doctores totales: {total_doctores_global}")
            print(f"\n📋 Detalle por tipo:")
            
            for r in results:
                tipo_nombre = r.get('tipo', 'N/A')
                num_esp = r.get('total_especialidades', 0)
                num_docs = sum(esp.get('total_doctores', 0) for esp in r.get('especialidades', []))
                print(f"   - {tipo_nombre}: {num_esp} especialidades, {num_docs} doctores")
            
            print("=" * 60)
            
        except Exception as e:
            print("=" * 60)
            print("❌ ERROR EN PASO 1")
            print("=" * 60)
            print(f"Tipo de error: {type(e).__name__}")
            print(f"Mensaje: {str(e)}")
            print("=" * 60)
            raise
        
        finally:
            # Always close the driver
            print("📌 Cerrando navegador...")
            self._close_driver()
            print("✅ Navegador cerrado")
        
        return results
    
    def _extract_registration_types(self) -> List[dict]:
        """
        Extract registration types from the main page table
        
        Returns:
            List of dictionaries with registration type data
        """
        results = []
        
        try:
            print("  📊 Buscando tabla de tipos de registros...")
            
            # Find the table
            table = self.driver.find_element(By.CSS_SELECTOR, "table[width='100%'][border='1']")
            print("  ✅ Tabla encontrada")
            
            # Find all rows
            rows = table.find_elements(By.TAG_NAME, "tr")
            print(f"  📋 Total de filas en la tabla: {len(rows)}")
            
            # Skip the header row (first row)
            for idx, row in enumerate(rows[1:], 1):
                try:
                    cells = row.find_elements(By.TAG_NAME, "td")
                    
                    if len(cells) >= 2:
                        # Extract link and type
                        link_element = cells[0].find_element(By.TAG_NAME, "a")
                        href = link_element.get_attribute("href")
                        tipo = cells[1].text.strip()
                        
                        # Extract key from URL (e.g., key=17)
                        key = None
                        if "key=" in href:
                            key = href.split("key=")[1].split("&")[0]
                        
                        registro_data = {
                            "tipo": tipo,
                            "url": href,
                            "key": key
                        }
                        
                        print(f"  📌 Fila {idx}: {tipo} (key={key})")
                        results.append(registro_data)
                    
                except Exception as e:
                    print(f"    ❌ Error extrayendo fila {idx}: {str(e)}")
                    continue
            
        except Exception as e:
            print(f"  ❌ Error extrayendo tipos de registros: {str(e)}")
            # Try to save page source for debugging
            try:
                with open("debug_extraction_error.html", "w", encoding="utf-8") as f:
                    f.write(self.driver.page_source)
                print(f"  💾 HTML de error guardado en 'debug_extraction_error.html'")
            except:
                pass
        
        return results
    
    def _extract_especialidades(self) -> List[dict]:
        """
        Extract specialties from a registration type page
        
        Returns:
            List of dictionaries with specialty data
        """
        especialidades = []
        
        try:
            # Find the table with specialties
            table = self.driver.find_element(By.CSS_SELECTOR, "table[width='100%'][border='1']")
            
            # Find all rows
            rows = table.find_elements(By.TAG_NAME, "tr")
            
            # Skip the header row (first row)
            for idx, row in enumerate(rows[1:], 1):
                try:
                    cells = row.find_elements(By.TAG_NAME, "td")
                    
                    if len(cells) >= 2:
                        # Extract link and specialty name
                        link_element = cells[0].find_element(By.TAG_NAME, "a")
                        href = link_element.get_attribute("href")
                        nombre = cells[1].text.strip()
                        
                        # Extract key from URL if present
                        key = None
                        if "key=" in href:
                            key = href.split("key=")[1].split("&")[0]
                        
                        especialidad_data = {
                            "nombre": nombre,
                            "url": href,
                            "key": key
                        }
                        
                        especialidades.append(especialidad_data)
                    
                except Exception as e:
                    continue
            
        except Exception as e:
            print(f"    ⚠️ Error extrayendo especialidades: {str(e)}")
        
        return especialidades
    
    def _extract_doctores(self) -> List[dict]:
        """
        Extract doctors from a specialty page
        
        Returns:
            List of dictionaries with doctor data
        """
        doctores = []
        
        try:
            # Find the table with doctors
            table = self.driver.find_element(By.CSS_SELECTOR, "table[width='100%'][border='1']")
            
            # Find all rows
            rows = table.find_elements(By.TAG_NAME, "tr")
            
            # Skip the header row (first row)
            for idx, row in enumerate(rows[1:], 1):
                try:
                    cells = row.find_elements(By.TAG_NAME, "td")
                    
                    # Expected columns: Detalle | CMP | Ap. paterno | Ap. materno | Nombres
                    if len(cells) >= 5:
                        # Extract detail link
                        detalle_url = None
                        try:
                            link_element = cells[0].find_element(By.TAG_NAME, "a")
                            detalle_url = link_element.get_attribute("href")
                        except:
                            pass
                        
                        # Extract doctor data
                        cmp = cells[1].text.strip()
                        ap_paterno = cells[2].text.strip()
                        ap_materno = cells[3].text.strip()
                        nombres = cells[4].text.strip()
                        
                        doctor_data = {
                            "cmp": cmp,
                            "apellido_paterno": ap_paterno,
                            "apellido_materno": ap_materno,
                            "nombres": nombres,
                            "nombre_completo": f"{nombres} {ap_paterno} {ap_materno}".strip(),
                            "detalle_url": detalle_url
                        }
                        
                        doctores.append(doctor_data)
                    
                except Exception as e:
                    continue
            
        except Exception as e:
            # Silently fail - some specialties might not have doctors
            self._log_error("Extract Doctores List", str(e))
            pass
        
        # Now iterate through doctors to get details
        # We do this AFTER extracting the list to avoid DOM detachment issues
        # Now iterate through doctors to get details
        # We do this AFTER extracting the list to avoid DOM detachment issues
        # Process all doctors
        total_docs = len(doctores)
        for i, doc in enumerate(doctores, 1):
            timestamp = datetime.datetime.now().strftime("%H:%M:%S")
            nombre_doc = doc.get('nombre_completo', 'Desconocido')
            print(f"          [{timestamp}] ⏳ ({i}/{total_docs}) Procesando: {nombre_doc[:40]}...")
            
            if doc.get("detalle_url"):
                try:
                    details = self._extract_doctor_detail(doc["detalle_url"])
                    doc.update(details)
                    # Optional: print success for detail
                    # print(f"          [{timestamp}]    ✅ Detalle OK")
                except Exception as e:
                    print(f"          [{timestamp}]    ❌ Error detalle: {e}")
                    self._log_error(f"Detail Loop ({doc['cmp']})", str(e))
            else:
                print(f"          [{timestamp}]    ℹ️ Sin URL de detalle")
        
        return doctores

    def _extract_doctor_detail(self, url: str) -> dict:
        """Extract detailed information from doctor's page"""
        detail = {
            "foto_base64": None,
            "estado": None,
            "email": None,
            "consejo_regional": None,
            "menciones": []
        }
        
        if not url:
            return detail
            
        try:
            self.driver.get(url)
            time.sleep(1) # Wait for load
            
            # 1. Extract Photo
            try:
                # Try multiple selectors for photo
                img = None
                try:
                    img = self.driver.find_element(By.CSS_SELECTOR, "img[src*='fotos/']")
                except:
                    # Try finding by ID or other attributes if specific class fails
                    try:
                        img = self.driver.find_element(By.XPATH, "//img[contains(@src, 'fotos/')]")
                    except:
                        pass
                
                if img:
                    src = img.get_attribute("src")
                    # print(f"          DEBUG: Foto encontrada: {src}")
                    detail["foto_base64"] = self._image_to_base64(src)
                else:
                    # print("          DEBUG: No se encontró elemento de foto")
                    pass
            except Exception as e:
                # print(f"          DEBUG: Error extrayendo foto: {e}")
                pass

            # 2. Extract Status (Estado) & Consejo Regional
            try:
                # Generic search for text in the whole body first to debug
                body_text = self.driver.find_element(By.TAG_NAME, "body").text
                
                if "HÁBIL" in body_text:
                    detail["estado"] = "HÁBIL"
                elif "NO HÁBIL" in body_text:
                    detail["estado"] = "NO HÁBIL"
                
                # Consejo Regional extraction
                try:
                    # Strategy 1: Regex on body text (Most robust if text is visible)
                    import re
                    # Look for "Consejo Regional" followed by optional colon and then the value until end of line
                    match = re.search(r"Consejo Regional\s*[:]?\s*([^\n]+)", body_text, re.IGNORECASE)
                    if match:
                        cr_value = match.group(1).strip()
                        # Filter out if it just matched the label or something empty
                        if len(cr_value) > 2 and "Foto" not in cr_value:
                             detail["consejo_regional"] = cr_value
                    
                    # Strategy 2: Element specific (if regex failed or we want to be sure)
                    if not detail["consejo_regional"]:
                        cr_elements = self.driver.find_elements(By.XPATH, "//*[contains(text(), 'Consejo Regional')]")
                        for elem in cr_elements:
                            text = elem.text.strip()
                            # If element has "Consejo Regional: VALUE"
                            if ":" in text:
                                parts = text.split(":", 1)
                                if len(parts) > 1 and len(parts[1].strip()) > 2:
                                    detail["consejo_regional"] = parts[1].strip()
                                    break
                            
                            # If value is in following sibling (common in tables: <td>Label</td><td>Value</td>)
                            try:
                                sibling = elem.find_element(By.XPATH, "./following-sibling::*")
                                if sibling and sibling.text.strip():
                                    detail["consejo_regional"] = sibling.text.strip()
                                    break
                            except:
                                pass
                except Exception as e:
                    print(f"          DEBUG: Error extrayendo Consejo Regional: {e}")
                    pass
            except:
                pass

            # 3. Extract Email
            try:
                email_elem = self.driver.find_element(By.XPATH, "//a[contains(@href, 'mailto:')]")
                detail["email"] = email_elem.text.strip()
            except:
                pass

            # 4. Extract Menciones Table
            try:
                print("          DEBUG: Buscando tabla de menciones...")
                
                # Strategy: Find the header "MENCIONES ASOCIADAS" and then look for the table following it
                # or look for the table headers "REGISTRO", "TIPO", "CÓDIGO", "FECHA"
                
                # Try finding the table by its headers
                table_rows = self.driver.find_elements(By.XPATH, "//tr[td[contains(text(), 'REGISTRO')] and td[contains(text(), 'TIPO')]]/following-sibling::tr")
                
                if not table_rows:
                     # Try a broader search if exact text match fails (case sensitivity etc)
                     table_rows = self.driver.find_elements(By.XPATH, "//tr[td[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'registro')]]/following-sibling::tr")

                print(f"          DEBUG: Filas de menciones encontradas: {len(table_rows)}")
                
                for row in table_rows:
                    cols = row.find_elements(By.TAG_NAME, "td")
                    # Ensure it's a data row, not a separator or empty
                    if len(cols) >= 3: 
                        # Check if it has valid data (sometimes empty rows exist)
                        registro = cols[0].text.strip()
                        if not registro:
                            continue
                            
                        mencion = {
                            "registro": registro,
                            "tipo": cols[1].text.strip() if len(cols) > 1 else "",
                            "codigo": cols[2].text.strip() if len(cols) > 2 else "",
                            "fecha": cols[3].text.strip() if len(cols) > 3 else ""
                        }
                        detail["menciones"].append(mencion)
                        print(f"          DEBUG: Mención encontrada: {mencion['registro']}")
            except Exception as e:
                print(f"          DEBUG: Error extrayendo menciones: {e}")
                pass

        except Exception as e:
            self._log_error(f"Detail Extraction ({url})", str(e))
            
        return detail
    
    def _extract_results(self) -> List[dict]:
        """
        Extract doctor information from the results page
        
        Returns:
            List of dictionaries with doctor data
        """
        results = []
        
        try:
            print("  📊 Buscando tabla de resultados...")
            
            # Wait for results table to appear
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "table"))
            )
            print("  ✅ Tabla encontrada")
            
            # Find all result rows (adjust selectors based on actual page structure)
            # This is a generic approach - may need adjustment based on actual HTML
            rows = self.driver.find_elements(By.CSS_SELECTOR, "table tr")
            print(f"  📋 Total de filas en la tabla: {len(rows)}")
            
            for idx, row in enumerate(rows[1:], 1):  # Skip header row
                try:
                    cells = row.find_elements(By.TAG_NAME, "td")
                    print(f"  📌 Fila {idx}: {len(cells)} celdas encontradas")
                    
                    if len(cells) >= 3:  # Ensure we have enough cells
                        doctor_data = {
                            "numero_cmp": cells[0].text.strip() if len(cells) > 0 else None,
                            "nombre_completo": cells[1].text.strip() if len(cells) > 1 else None,
                            "especialidad": cells[2].text.strip() if len(cells) > 2 else None,
                            "estado": cells[3].text.strip() if len(cells) > 3 else None,
                            "consejo_regional": cells[4].text.strip() if len(cells) > 4 else None,
                            "fecha_colegiatura": cells[5].text.strip() if len(cells) > 5 else None,
                        }
                        print(f"    ✅ Datos extraídos: CMP={doctor_data['numero_cmp']}, Nombre={doctor_data['nombre_completo']}")
                        results.append(doctor_data)
                    else:
                        print(f"    ⚠️ Fila {idx} ignorada: no tiene suficientes celdas")
                
                except Exception as e:
                    print(f"    ❌ Error extrayendo fila {idx}: {str(e)}")
                    continue
            
            # If no results found in table, check for "no results" message
            if not results:
                print("  ⚠️ No se encontraron resultados en la tabla")
                print("  🔍 Buscando mensaje de 'sin resultados'...")
                try:
                    no_results = self.driver.find_element(By.XPATH, "//*[contains(text(), 'No se encontraron') or contains(text(), 'no se encontró')]")
                    if no_results:
                        print(f"  ℹ️ Mensaje encontrado: {no_results.text}")
                        return []
                except:
                    print("  ℹ️ No se encontró mensaje de 'sin resultados'")
                    pass
        
        except Exception as e:
            print(f"  ❌ Error extrayendo resultados: {str(e)}")
            print(f"  📄 Intentando obtener información de la página...")
            # Try to get page source for debugging
            try:
                page_source = self.driver.page_source
                print(f"  📏 Longitud del HTML: {len(page_source)} caracteres")
                
                # Save page source for debugging
                with open("debug_page_source.html", "w", encoding="utf-8") as f:
                    f.write(page_source)
                print("  💾 HTML guardado en 'debug_page_source.html'")
                
                # Try to find any tables
                all_tables = self.driver.find_elements(By.TAG_NAME, "table")
                print(f"  📊 Total de tablas en la página: {len(all_tables)}")
                
            except Exception as debug_error:
                print(f"  ❌ Error en debugging: {str(debug_error)}")
        
        return results
    
    def get_page_screenshot(self, filename: str = "screenshot.png"):
        """
        Take a screenshot of the current page (useful for debugging)
        
        Args:
            filename: Name of the screenshot file
        """
        if self.driver:
            self.driver.save_screenshot(filename)
            print(f"Screenshot saved as {filename}")


# Singleton instance
_scraper_instance = None

def get_scraper(headless: bool = True) -> CMPScraper:
    """
    Get or create a scraper instance
    
    Args:
        headless: Run in headless mode
        
    Returns:
        CMPScraper instance
    """
    global _scraper_instance
    if _scraper_instance is None:
        _scraper_instance = CMPScraper(headless=headless)
    return _scraper_instance
