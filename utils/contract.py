from fastapi import FastAPI, Form
from fastapi.responses import StreamingResponse, HTMLResponse
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from io import BytesIO
from datetime import datetime

app = FastAPI()

# --- 1. 前端页面 (HTML/CSS) ---
@app.get("/", response_class=HTMLResponse)
async def get_form():
    return """
    <html>
        <head>
            <title>Forward Contract Registration</title>
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <style>
                body { font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif; background-color: #f9fbfb; display: flex; justify-content: center; align-items: center; min-height: 100vh; margin: 0; padding: 20px; }
                .form-container { background: white; width: 100%; max-width: 500px; padding: 40px; border-radius: 8px; box-shadow: 0 4px 20px rgba(0,0,0,0.05); }
                .logo { text-align: center; color: #44c78d; font-size: 24px; font-weight: bold; margin-bottom: 20px; display: flex; justify-content: center; align-items: center; gap: 8px; }
                .header-banner { background-color: #f0f9f5; color: #333; text-align: center; padding: 15px; font-size: 18px; margin-bottom: 30px; border-radius: 4px; border: 1px solid #e0eee8; }
                .input-group { margin-bottom: 15px; }
                label { display: block; color: #333; font-size: 14px; font-weight: 600; margin-bottom: 8px; }
                input, select { width: 100%; padding: 12px; border: 1px solid #d1d9e2; border-radius: 6px; font-size: 14px; color: #333; box-sizing: border-box; background-color: white; }
                input:focus { outline: none; border-color: #44c78d; box-shadow: 0 0 0 2px rgba(68,199,141,0.1); }
                button { width: 100%; padding: 14px; background-color: #44c78d; color: white; border: none; border-radius: 6px; font-size: 16px; font-weight: bold; cursor: pointer; transition: background 0.2s; margin-top: 10px; }
                button:hover { background-color: #38a876; }
                .footer-text { text-align: center; font-size: 12px; color: #999; margin-top: 20px; line-height: 1.5; }
            </style>
        </head>
        <body>
            <div class="form-container">
                <div class="logo">🌿 ForwardContract</div>
                <div class="header-banner">Contract Registration Form</div>
                
                <form action="/submit-contract" method="post">
                    <div class="input-group">
                        <label>Farmer Name (Seller)</label>
                        <input type="text" name="seller_name" placeholder="Full Name" required>
                    </div>

                    <div class="input-group">
                        <label>Shop / Buyer Name</label>
                        <input type="text" name="buyer_name" placeholder="Company Name" required>
                    </div>

                    <div class="input-group">
                        <label>Delivery Location (Address)</label>
                        <input type="text" name="delivery_location" placeholder="Full address for delivery" required>
                    </div>

                    <div class="input-group">
                        <label>Delivery Date</label>
                        <input type="date" name="delivery_date" required>
                    </div>

                    <div class="input-group">
                        <label>Quantity (kg)</label>
                        <input type="number" name="qty" placeholder="e.g. 1000" required>
                    </div>

                    <div class="input-group">
                        <label>Locked Price (RM/kg)</label>
                        <input type="number" step="0.01" name="price" placeholder="e.g. 9.40" required>
                    </div>

                    <div class="input-group">
                        <label>Payment Method</label>
                        <select name="payment_method">
                            <option value="Bank Transfer">Bank Transfer</option>
                            <option value="Cash on Delivery">Cash on Delivery</option>
                            <option value="E-Wallet">E-Wallet</option>
                        </select>
                    </div>

                    <button type="submit">Generate PDF Contract</button>
                </form>
                <div class="footer-text">
                    This tool helps independent farmers hedge against corn price volatility and improve credit visibility.
                </div>
            </div>
        </body>
    </html>
    """

# --- 2. 后端逻辑 (PDF Generation) ---
@app.post("/submit-contract")
async def handle_form(
    seller_name: str = Form(...),
    buyer_name: str = Form(...),
    delivery_location: str = Form(...),
    qty: float = Form(...),
    price: float = Form(...),
    delivery_date: str = Form(...),
    payment_method: str = Form(...)
):
    # 根据用户点击提交的时刻，自动抓取当天的日期
    reg_date = datetime.now().strftime("%d %B %Y")
    
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    
    # 构造 PDF 页面内容
    elements = [
        Paragraph("<b>SALES AND PURCHASE AGREEMENT (FORWARD CONTRACT)</b>", styles['Title']),
        Spacer(1, 10),
        # 自动生成的注册日期
        Paragraph(f"<b>Registration Date:</b> {reg_date}", styles['Normal']),
        Spacer(1, 20),
        
        Paragraph(f"<b>Seller Information:</b> {seller_name}", styles['Normal']),
        Paragraph(f"<b>Buyer Information:</b> {buyer_name}", styles['Normal']),
        Spacer(1, 15),
        
        Paragraph(f"<b>Delivery Location:</b> {delivery_location}", styles['Normal']),
        Paragraph(f"<b>Delivery Date:</b> {delivery_date}", styles['Normal']),
        Paragraph(f"<b>Agreed Quantity:</b> {qty} kg", styles['Normal']),
        Paragraph(f"<b>Locked Price:</b> RM {price} per kg", styles['Normal']),
        Paragraph(f"<b>Payment Method:</b> {payment_method}", styles['Normal']),
        
        Spacer(1, 30),
        Paragraph("<b>TERMS & CONDITIONS:</b>", styles['Normal']),
        Paragraph("1. This price is fixed to hedge against feed cost volatility (e.g. Corn imports).", styles['Normal']),
        Paragraph("2. This document serves as a record for Agriculture Value Chain Finance (AVCF).", styles['Normal']),
        
        Spacer(1, 50),
        Paragraph("__________________________&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;__________________________", styles['Normal']),
        Paragraph("Seller Signature&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;Buyer Signature", styles['Normal'])
    ]
    
    doc.build(elements)
    buffer.seek(0)
    
    # 返回生成的 PDF 文件下载
    return StreamingResponse(
        buffer, 
        media_type="application/pdf", 
        headers={"Content-Disposition": f"attachment; filename=Forward_Contract_{seller_name}.pdf"}
    )