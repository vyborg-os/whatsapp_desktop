"""
File Management Skill - Handles file operations and organization.
"""

import logging
import shutil
import hashlib
from typing import Dict, List, Optional, Any
from pathlib import Path
from datetime import datetime
import mimetypes

from .base_skill import BaseSkill

logger = logging.getLogger(__name__)

class FileSkill(BaseSkill):
    """Skill for file management and organization."""
    
    def __init__(self, config):
        super().__init__(config)
        self.downloads_dir = config.downloads_dir
        self.allowed_extensions = config.security.allowed_file_extensions
    
    def is_available(self) -> bool:
        """File operations are always available."""
        return True
    
    def get_description(self) -> str:
        """Get description of this skill."""
        return "Manages files - organize, move, copy, tag, and search files"
    
    def get_available_actions(self) -> Dict[str, Dict[str, Any]]:
        """Get available file actions."""
        return {
            "organize_downloads": {
                "description": "Organize files in downloads folder by type",
                "params": ["source_dir", "create_folders"],
                "required": []
            },
            "move_file": {
                "description": "Move a file to a new location",
                "params": ["source_path", "destination_path"],
                "required": ["source_path", "destination_path"]
            },
            "copy_file": {
                "description": "Copy a file to a new location",
                "params": ["source_path", "destination_path"],
                "required": ["source_path", "destination_path"]
            },
            "tag_file": {
                "description": "Add tags to a file for organization",
                "params": ["file_path", "tags"],
                "required": ["file_path", "tags"]
            },
            "search_files": {
                "description": "Search for files by name, type, or tags",
                "params": ["query", "search_dir", "file_type"],
                "required": ["query"]
            },
            "get_file_info": {
                "description": "Get detailed information about a file",
                "params": ["file_path"],
                "required": ["file_path"]
            },
            "clean_duplicates": {
                "description": "Find and remove duplicate files",
                "params": ["directory", "dry_run"],
                "required": ["directory"]
            },
            "create_folder": {
                "description": "Create a new folder",
                "params": ["folder_path"],
                "required": ["folder_path"]
            }
        }
    
    async def execute_action(self, action_name: str, params: Dict[str, Any]) -> str:
        """Execute a file management action."""
        if not self._rate_limit_check():
            return "Rate limit exceeded, please wait"
        
        self.log_action(action_name, params)
        
        try:
            if action_name == "organize_downloads":
                return await self._organize_downloads(
                    params.get('source_dir', str(self.downloads_dir)),
                    params.get('create_folders', True)
                )
            
            elif action_name == "move_file":
                return await self._move_file(params['source_path'], params['destination_path'])
            
            elif action_name == "copy_file":
                return await self._copy_file(params['source_path'], params['destination_path'])
            
            elif action_name == "tag_file":
                return await self._tag_file(params['file_path'], params['tags'])
            
            elif action_name == "search_files":
                return await self._search_files(
                    params['query'],
                    params.get('search_dir'),
                    params.get('file_type')
                )
            
            elif action_name == "get_file_info":
                return await self._get_file_info(params['file_path'])
            
            elif action_name == "clean_duplicates":
                return await self._clean_duplicates(
                    params['directory'],
                    params.get('dry_run', True)
                )
            
            elif action_name == "create_folder":
                return await self._create_folder(params['folder_path'])
            
            else:
                return f"Unknown action: {action_name}"
                
        except Exception as e:
            error_msg = f"File operation failed: {e}"
            logger.error(error_msg)
            return error_msg
    
    async def _organize_downloads(self, source_dir: str, create_folders: bool) -> str:
        """Organize files in downloads folder by type."""
        try:
            source_path = Path(source_dir)
            if not source_path.exists():
                return f"❌ Directory not found: {source_dir}"
            
            # Define file type categories
            categories = {
                'images': ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.svg'],
                'documents': ['.pdf', '.doc', '.docx', '.txt', '.rtf', '.odt'],
                'spreadsheets': ['.xls', '.xlsx', '.csv', '.ods'],
                'presentations': ['.ppt', '.pptx', '.odp'],
                'videos': ['.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv'],
                'audio': ['.mp3', '.wav', '.flac', '.aac', '.ogg'],
                'archives': ['.zip', '.rar', '.7z', '.tar', '.gz'],
                'executables': ['.exe', '.msi', '.dmg', '.pkg', '.deb', '.rpm']
            }
            
            moved_files = []
            
            # Process each file
            for file_path in source_path.iterdir():
                if file_path.is_file():
                    file_ext = file_path.suffix.lower()
                    
                    # Find category
                    category = 'other'
                    for cat_name, extensions in categories.items():
                        if file_ext in extensions:
                            category = cat_name
                            break
                    
                    # Create category folder if needed
                    if create_folders:
                        category_dir = source_path / category
                        category_dir.mkdir(exist_ok=True)
                        
                        # Move file
                        new_path = category_dir / file_path.name
                        if not new_path.exists():
                            shutil.move(str(file_path), str(new_path))
                            moved_files.append(f"{file_path.name} → {category}/")
            
            if moved_files:
                return f"📁 Organized {len(moved_files)} files:\n" + "\n".join(moved_files)
            else:
                return "📁 No files to organize"
                
        except Exception as e:
            return f"❌ Failed to organize downloads: {e}"
    
    async def _move_file(self, source_path: str, destination_path: str) -> str:
        """Move a file to a new location."""
        try:
            src = Path(source_path)
            dst = Path(destination_path)
            
            if not src.exists():
                return f"❌ Source file not found: {source_path}"
            
            # Create destination directory if needed
            dst.parent.mkdir(parents=True, exist_ok=True)
            
            # Move file
            shutil.move(str(src), str(dst))
            return f"✅ Moved: {src.name} → {dst}"
            
        except Exception as e:
            return f"❌ Failed to move file: {e}"
    
    async def _copy_file(self, source_path: str, destination_path: str) -> str:
        """Copy a file to a new location."""
        try:
            src = Path(source_path)
            dst = Path(destination_path)
            
            if not src.exists():
                return f"❌ Source file not found: {source_path}"
            
            # Create destination directory if needed
            dst.parent.mkdir(parents=True, exist_ok=True)
            
            # Copy file
            shutil.copy2(str(src), str(dst))
            return f"✅ Copied: {src.name} → {dst}"
            
        except Exception as e:
            return f"❌ Failed to copy file: {e}"
    
    async def _tag_file(self, file_path: str, tags: List[str]) -> str:
        """Add tags to a file for organization."""
        try:
            # Store tags in memory manager
            if hasattr(self.config, 'memory_manager'):
                file_hash = await self.config.memory_manager.store_file(file_path, tags)
                return f"🏷️ Tagged file {Path(file_path).name} with: {', '.join(tags)}"
            else:
                return "🏷️ File tagging requires memory system"
                
        except Exception as e:
            return f"❌ Failed to tag file: {e}"
    
    async def _search_files(self, query: str, search_dir: Optional[str], file_type: Optional[str]) -> str:
        """Search for files by name, type, or tags."""
        try:
            search_path = Path(search_dir) if search_dir else self.downloads_dir
            if not search_path.exists():
                return f"❌ Search directory not found: {search_dir}"
            
            found_files = []
            
            # Search by filename
            for file_path in search_path.rglob("*"):
                if file_path.is_file():
                    # Check filename match
                    if query.lower() in file_path.name.lower():
                        # Check file type filter
                        if not file_type or file_path.suffix.lower() == f".{file_type.lower()}":
                            found_files.append(str(file_path))
            
            if found_files:
                return f"🔍 Found {len(found_files)} files:\n" + "\n".join(found_files[:20])
            else:
                return f"🔍 No files found matching '{query}'"
                
        except Exception as e:
            return f"❌ Failed to search files: {e}"
    
    async def _get_file_info(self, file_path: str) -> str:
        """Get detailed information about a file."""
        try:
            path = Path(file_path)
            if not path.exists():
                return f"❌ File not found: {file_path}"
            
            stat = path.stat()
            
            # Get file type
            mime_type, _ = mimetypes.guess_type(str(path))
            
            # Calculate hash
            file_hash = hashlib.md5(path.read_bytes()).hexdigest()
            
            info = f"""📄 File Information:
Name: {path.name}
Path: {path.absolute()}
Size: {stat.st_size:,} bytes ({stat.st_size / 1024 / 1024:.2f} MB)
Type: {mime_type or 'Unknown'}
Extension: {path.suffix}
Created: {datetime.fromtimestamp(stat.st_ctime).strftime('%Y-%m-%d %H:%M:%S')}
Modified: {datetime.fromtimestamp(stat.st_mtime).strftime('%Y-%m-%d %H:%M:%S')}
Hash (MD5): {file_hash}"""
            
            return info
            
        except Exception as e:
            return f"❌ Failed to get file info: {e}"
    
    async def _clean_duplicates(self, directory: str, dry_run: bool) -> str:
        """Find and remove duplicate files."""
        try:
            dir_path = Path(directory)
            if not dir_path.exists():
                return f"❌ Directory not found: {directory}"
            
            # Find duplicates by hash
            file_hashes = {}
            duplicates = []
            
            for file_path in dir_path.rglob("*"):
                if file_path.is_file():
                    file_hash = hashlib.md5(file_path.read_bytes()).hexdigest()
                    
                    if file_hash in file_hashes:
                        duplicates.append((file_path, file_hashes[file_hash]))
                    else:
                        file_hashes[file_hash] = file_path
            
            if not duplicates:
                return "✅ No duplicate files found"
            
            if dry_run:
                duplicate_list = [f"{dup[0].name} (duplicate of {dup[1].name})" for dup in duplicates]
                return f"🔍 Found {len(duplicates)} duplicates (dry run):\n" + "\n".join(duplicate_list)
            else:
                # Remove duplicates
                removed_count = 0
                for duplicate_file, original_file in duplicates:
                    try:
                        duplicate_file.unlink()
                        removed_count += 1
                    except Exception as e:
                        logger.warning(f"Could not remove {duplicate_file}: {e}")
                
                return f"🗑️ Removed {removed_count} duplicate files"
                
        except Exception as e:
            return f"❌ Failed to clean duplicates: {e}"
    
    async def _create_folder(self, folder_path: str) -> str:
        """Create a new folder."""
        try:
            path = Path(folder_path)
            path.mkdir(parents=True, exist_ok=True)
            return f"📁 Created folder: {path.absolute()}"
            
        except Exception as e:
            return f"❌ Failed to create folder: {e}"
