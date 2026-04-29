"""
二维码识别模块
从 PDF 发票中提取二维码信息
"""

import os
import fitz  # PyMuPDF
from PIL import Image
from pyzbar.pyzbar import decode
import io
from typing import Dict, List, Optional, Any
from dataclasses import dataclass


@dataclass
class QRCodeData:
    """二维码数据结构"""
    type: str  # 二维码类型（如 QRCODE）
    data: str  # 原始数据
    page: int  # 页码
    image_index: int  # 图片索引
    # 解析后的字段
    province_code: str = ""  # 省份代码
    invoice_code: str = ""  # 发票代码
    invoice_number: str = ""  # 发票号码
    amount: str = ""  # 金额
    date: str = ""  # 开票日期
    check_code: str = ""  # 校验码
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            'type': self.type,
            'data': self.data,
            'page': self.page,
            'image_index': self.image_index,
            'province_code': self.province_code,
            'invoice_code': self.invoice_code,
            'invoice_number': self.invoice_number,
            'amount': self.amount,
            'date': self.date,
            'check_code': self.check_code,
        }


class QRCodeExtractor:
    """二维码提取器"""
    
    def __init__(self):
        """初始化二维码提取器"""
        pass
    
    def extract_from_pdf(self, pdf_path: str) -> List[QRCodeData]:
        """
        从 PDF 文件中提取二维码信息
        
        Args:
            pdf_path: PDF 文件路径
        
        Returns:
            二维码数据列表
        """
        qr_results: List[QRCodeData] = []
        
        try:
            doc = fitz.open(pdf_path)
            
            # 遍历每一页
            for page_num in range(len(doc)):
                page = doc[page_num]
                
                # 获取页面上的所有图片
                image_list = page.get_images(full=True)
                
                # 遍历所有图片
                for img_index, img_info in enumerate(image_list):
                    xref = img_info[0]
                    
                    try:
                        # 提取图片
                        base_image = doc.extract_image(xref)
                        image_bytes = base_image["image"]
                        
                        # 转换为 PIL Image
                        img = Image.open(io.BytesIO(image_bytes))
                        
                        # 使用 pyzbar 识别二维码
                        decoded_objects = decode(img)
                        
                        if decoded_objects:
                            for qr_obj in decoded_objects:
                                # 创建二维码数据对象
                                qr_data = QRCodeData(
                                    type=qr_obj.type,
                                    data=qr_obj.data.decode('utf-8', errors='ignore'),
                                    page=page_num + 1,
                                    image_index=img_index + 1
                                )
                                
                                # 解析二维码数据
                                self._parse_qr_data(qr_data)
                                
                                qr_results.append(qr_data)
                    
                    except Exception as e:
                        # 继续处理下一个图片
                        continue
            
            doc.close()
            
        except Exception as e:
            # PDF 处理失败，返回空列表
            pass
        
        return qr_results
    
    def _parse_qr_data(self, qr_data: QRCodeData) -> None:
        """
        解析二维码数据
        
        数据格式：01,省份代码,,发票号码，金额，日期，校验码
        
        Args:
            qr_data: 二维码数据对象
        """
        parts = qr_data.data.split(',')
        
        if len(parts) >= 2:
            qr_data.province_code = parts[1].strip()
        
        if len(parts) >= 4:
            qr_data.invoice_number = parts[3].strip()
        
        if len(parts) >= 5:
            qr_data.amount = parts[4].strip()
        
        if len(parts) >= 6:
            qr_data.date = parts[5].strip()
        
        if len(parts) >= 7:
            qr_data.check_code = parts[6].strip() if len(parts) > 6 else ""
    
    def get_best_qr_code(self, qr_codes: List[QRCodeData]) -> Optional[QRCodeData]:
        """
        从多个二维码中选择最佳的一个
        
        选择策略：
        1. 优先选择包含完整信息的二维码
        2. 优先选择第 1 页的二维码
        3. 优先选择第一个图片中的二维码
        
        Args:
            qr_codes: 二维码列表
        
        Returns:
            最佳二维码，如果没有则返回 None
        """
        if not qr_codes:
            return None
        
        # 筛选包含发票号码的二维码
        valid_qr_codes = [
            qr for qr in qr_codes 
            if qr.invoice_number and qr.amount and qr.date
        ]
        
        if valid_qr_codes:
            # 返回第一个有效的二维码
            return valid_qr_codes[0]
        
        # 如果没有完全有效的，返回第一个
        return qr_codes[0]
    
    def extract_to_dict(self, pdf_path: str) -> Dict[str, Any]:
        """
        提取二维码信息并转换为字典
        
        Args:
            pdf_path: PDF 文件路径
        
        Returns:
            包含二维码信息的字典
        """
        qr_codes = self.extract_from_pdf(pdf_path)
        best_qr = self.get_best_qr_code(qr_codes)
        
        if best_qr:
            return best_qr.to_dict()
        
        return {}
