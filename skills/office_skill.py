"""
Office Skill - Automates Microsoft Office applications.
"""

import logging
from typing import Dict, List, Optional, Any
from pathlib import Path
import subprocess
import platform

try:
    import win32com.client
    WIN32_AVAILABLE = True
except ImportError:
    WIN32_AVAILABLE = False

from .base_skill import BaseSkill

logger = logging.getLogger(__name__)

class OfficeSkill(BaseSkill):
    """Skill for automating Microsoft Office applications."""
    
    def __init__(self, config):
        super().__init__(config)
        self.system = platform.system()
        self.word_app = None
        self.excel_app = None
        self.powerpoint_app = None
        
        self._initialize_office()
    
    def _initialize_office(self):
        """Initialize Office applications."""
        if self.system == "Windows" and WIN32_AVAILABLE:
            try:
                # Initialize COM objects lazily
                logger.info("✅ Windows COM available for Office automation")
            except Exception as e:
                logger.warning(f"Office COM initialization warning: {e}")
        elif self.system == "Darwin":  # macOS
            logger.info("✅ macOS Office automation available via AppleScript")
        else:
            logger.warning("Office automation may be limited on this platform")
    
    def is_available(self) -> bool:
        """Check if Office automation is available."""
        if self.system == "Windows":
            return WIN32_AVAILABLE
        elif self.system == "Darwin":
            return True  # AppleScript is available on macOS
        return False
    
    def get_description(self) -> str:
        """Get description of this skill."""
        return "Automates Microsoft Office - Word, Excel, PowerPoint operations"
    
    def get_available_actions(self) -> Dict[str, Dict[str, Any]]:
        """Get available Office actions."""
        return {
            "create_word_doc": {
                "description": "Create a new Word document",
                "params": ["content", "file_path", "template"],
                "required": ["content"]
            },
            "read_word_doc": {
                "description": "Read content from a Word document",
                "params": ["file_path"],
                "required": ["file_path"]
            },
            "create_excel_sheet": {
                "description": "Create a new Excel spreadsheet",
                "params": ["data", "file_path", "sheet_name"],
                "required": ["data"]
            },
            "read_excel_data": {
                "description": "Read data from Excel spreadsheet",
                "params": ["file_path", "sheet_name", "range"],
                "required": ["file_path"]
            },
            "create_powerpoint": {
                "description": "Create a PowerPoint presentation",
                "params": ["slides", "file_path", "template"],
                "required": ["slides"]
            },
            "export_pdf": {
                "description": "Export Office document to PDF",
                "params": ["source_path", "output_path"],
                "required": ["source_path"]
            },
            "open_document": {
                "description": "Open an Office document",
                "params": ["file_path", "application"],
                "required": ["file_path"]
            }
        }
    
    async def execute_action(self, action_name: str, params: Dict[str, Any]) -> str:
        """Execute an Office action."""
        if not self.is_available():
            return "❌ Office automation not available on this platform"
        
        if not self._rate_limit_check():
            return "Rate limit exceeded, please wait"
        
        self.log_action(action_name, params)
        
        try:
            if action_name == "create_word_doc":
                return await self._create_word_doc(
                    params['content'],
                    params.get('file_path'),
                    params.get('template')
                )
            
            elif action_name == "read_word_doc":
                return await self._read_word_doc(params['file_path'])
            
            elif action_name == "create_excel_sheet":
                return await self._create_excel_sheet(
                    params['data'],
                    params.get('file_path'),
                    params.get('sheet_name', 'Sheet1')
                )
            
            elif action_name == "read_excel_data":
                return await self._read_excel_data(
                    params['file_path'],
                    params.get('sheet_name'),
                    params.get('range')
                )
            
            elif action_name == "create_powerpoint":
                return await self._create_powerpoint(
                    params['slides'],
                    params.get('file_path'),
                    params.get('template')
                )
            
            elif action_name == "export_pdf":
                return await self._export_pdf(params['source_path'], params.get('output_path'))
            
            elif action_name == "open_document":
                return await self._open_document(params['file_path'], params.get('application'))
            
            else:
                return f"Unknown action: {action_name}"
                
        except Exception as e:
            error_msg = f"Office action failed: {e}"
            logger.error(error_msg)
            return error_msg
    
    async def _create_word_doc(self, content: str, file_path: Optional[str], template: Optional[str]) -> str:
        """Create a new Word document."""
        try:
            if not file_path:
                file_path = self.config.downloads_dir / "office" / "new_document.docx"
                Path(file_path).parent.mkdir(parents=True, exist_ok=True)
            
            if self.system == "Windows" and WIN32_AVAILABLE:
                return await self._create_word_doc_windows(content, file_path, template)
            elif self.system == "Darwin":
                return await self._create_word_doc_macos(content, file_path, template)
            else:
                return "❌ Word automation not supported on this platform"
                
        except Exception as e:
            return f"❌ Failed to create Word document: {e}"
    
    async def _create_word_doc_windows(self, content: str, file_path: str, template: Optional[str]) -> str:
        """Create Word document on Windows using COM."""
        try:
            word = win32com.client.Dispatch("Word.Application")
            word.Visible = False
            
            if template and Path(template).exists():
                doc = word.Documents.Add(Template=template)
            else:
                doc = word.Documents.Add()
            
            # Add content
            doc.Content.Text = content
            
            # Save document
            doc.SaveAs(str(Path(file_path).absolute()))
            doc.Close()
            word.Quit()
            
            return f"✅ Word document created: {file_path}"
            
        except Exception as e:
            return f"❌ Windows Word automation failed: {e}"
    
    async def _create_word_doc_macos(self, content: str, file_path: str, template: Optional[str]) -> str:
        """Create Word document on macOS using AppleScript."""
        try:
            # Simple implementation - create RTF file
            rtf_content = f"{{\\rtf1\\ansi\\deff0 {content}}}"
            
            with open(file_path, 'w') as f:
                f.write(rtf_content)
            
            return f"✅ Document created: {file_path}"
            
        except Exception as e:
            return f"❌ macOS Word automation failed: {e}"
    
    async def _read_word_doc(self, file_path: str) -> str:
        """Read content from a Word document."""
        try:
            if not Path(file_path).exists():
                return f"❌ File not found: {file_path}"
            
            if self.system == "Windows" and WIN32_AVAILABLE:
                word = win32com.client.Dispatch("Word.Application")
                word.Visible = False
                doc = word.Documents.Open(str(Path(file_path).absolute()))
                content = doc.Content.Text
                doc.Close()
                word.Quit()
                return f"📄 Document content:\n{content[:1000]}..."
            else:
                # Fallback: try to read as plain text
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                return f"📄 Document content (plain text):\n{content[:1000]}..."
                
        except Exception as e:
            return f"❌ Failed to read Word document: {e}"
    
    async def _create_excel_sheet(self, data: List[List[Any]], file_path: Optional[str], sheet_name: str) -> str:
        """Create a new Excel spreadsheet."""
        try:
            if not file_path:
                file_path = self.config.downloads_dir / "office" / "new_spreadsheet.xlsx"
                Path(file_path).parent.mkdir(parents=True, exist_ok=True)
            
            if self.system == "Windows" and WIN32_AVAILABLE:
                excel = win32com.client.Dispatch("Excel.Application")
                excel.Visible = False
                workbook = excel.Workbooks.Add()
                worksheet = workbook.ActiveSheet
                worksheet.Name = sheet_name
                
                # Add data
                for row_idx, row_data in enumerate(data, 1):
                    for col_idx, cell_data in enumerate(row_data, 1):
                        worksheet.Cells(row_idx, col_idx).Value = cell_data
                
                workbook.SaveAs(str(Path(file_path).absolute()))
                workbook.Close()
                excel.Quit()
                
                return f"✅ Excel spreadsheet created: {file_path}"
            else:
                # Fallback: create CSV
                import csv
                csv_path = str(file_path).replace('.xlsx', '.csv')
                with open(csv_path, 'w', newline='') as f:
                    writer = csv.writer(f)
                    writer.writerows(data)
                return f"✅ CSV file created: {csv_path}"
                
        except Exception as e:
            return f"❌ Failed to create Excel spreadsheet: {e}"
    
    async def _read_excel_data(self, file_path: str, sheet_name: Optional[str], range_spec: Optional[str]) -> str:
        """Read data from Excel spreadsheet."""
        try:
            if not Path(file_path).exists():
                return f"❌ File not found: {file_path}"
            
            if self.system == "Windows" and WIN32_AVAILABLE:
                excel = win32com.client.Dispatch("Excel.Application")
                excel.Visible = False
                workbook = excel.Workbooks.Open(str(Path(file_path).absolute()))
                
                if sheet_name:
                    worksheet = workbook.Sheets(sheet_name)
                else:
                    worksheet = workbook.ActiveSheet
                
                if range_spec:
                    data = worksheet.Range(range_spec).Value
                else:
                    # Read used range
                    used_range = worksheet.UsedRange
                    data = used_range.Value
                
                workbook.Close()
                excel.Quit()
                
                return f"📊 Excel data:\n{str(data)[:1000]}..."
            else:
                return "❌ Excel reading not fully supported on this platform"
                
        except Exception as e:
            return f"❌ Failed to read Excel data: {e}"
    
    async def _create_powerpoint(self, slides: List[Dict[str, str]], file_path: Optional[str], template: Optional[str]) -> str:
        """Create a PowerPoint presentation."""
        try:
            if not file_path:
                file_path = self.config.downloads_dir / "office" / "new_presentation.pptx"
                Path(file_path).parent.mkdir(parents=True, exist_ok=True)
            
            if self.system == "Windows" and WIN32_AVAILABLE:
                ppt = win32com.client.Dispatch("PowerPoint.Application")
                ppt.Visible = True
                presentation = ppt.Presentations.Add()
                
                for slide_data in slides:
                    slide = presentation.Slides.Add(presentation.Slides.Count + 1, 1)  # ppLayoutText
                    slide.Shapes.Title.TextFrame.TextRange.Text = slide_data.get('title', 'Slide Title')
                    if 'content' in slide_data:
                        slide.Shapes.Placeholders(2).TextFrame.TextRange.Text = slide_data['content']
                
                presentation.SaveAs(str(Path(file_path).absolute()))
                presentation.Close()
                ppt.Quit()
                
                return f"✅ PowerPoint presentation created: {file_path}"
            else:
                return "❌ PowerPoint automation not supported on this platform"
                
        except Exception as e:
            return f"❌ Failed to create PowerPoint presentation: {e}"
    
    async def _export_pdf(self, source_path: str, output_path: Optional[str]) -> str:
        """Export Office document to PDF."""
        try:
            if not Path(source_path).exists():
                return f"❌ Source file not found: {source_path}"
            
            if not output_path:
                output_path = str(Path(source_path).with_suffix('.pdf'))
            
            # This is a simplified implementation
            return f"📄 PDF export not fully implemented yet (would export {source_path} to {output_path})"
            
        except Exception as e:
            return f"❌ Failed to export PDF: {e}"
    
    async def _open_document(self, file_path: str, application: Optional[str]) -> str:
        """Open an Office document."""
        try:
            if not Path(file_path).exists():
                return f"❌ File not found: {file_path}"
            
            if self.system == "Windows":
                subprocess.Popen(f'start "" "{file_path}"', shell=True)
            elif self.system == "Darwin":
                subprocess.Popen(["open", file_path])
            else:
                subprocess.Popen(["xdg-open", file_path])
            
            return f"✅ Opened document: {file_path}"
            
        except Exception as e:
            return f"❌ Failed to open document: {e}"
