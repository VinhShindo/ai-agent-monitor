/**
 * PDF export using html2canvas + jsPDF
 * Captures the DOM via html2canvas so Vietnamese fonts render correctly.
 * jsPDF is used only for pagination — no Vietnamese text rendered by jsPDF.
 */
import jsPDF from 'jspdf';
import html2canvas from 'html2canvas';

async function captureElement(element: HTMLElement): Promise<HTMLCanvasElement> {
    return html2canvas(element, {
        scale: 2,
        useCORS: true,
        allowTaint: true,
        backgroundColor: '#ffffff',
        logging: false,
        windowWidth: element.scrollWidth,
        windowHeight: element.scrollHeight,
    });
}

export async function exportElementToPDF(element: HTMLElement, filename: string) {
    // Expand element so nothing is clipped before capture
    const prevOverflow = element.style.overflow;
    const prevMaxHeight = element.style.maxHeight;
    element.style.overflow = 'visible';
    element.style.maxHeight = 'none';

    const canvas = await captureElement(element);

    element.style.overflow = prevOverflow;
    element.style.maxHeight = prevMaxHeight;

    const pageW = 210;  // A4 mm
    const pageH = 297;
    const margin = 8;
    const footerH = 6;
    const contentW = pageW - margin * 2;
    const sliceH = pageH - margin * 2 - footerH; // usable height per page
    const imgH = (canvas.height * contentW) / canvas.width;

    const doc = new jsPDF({ orientation: 'portrait', unit: 'mm', format: 'a4' });

    let yOffset = 0;
    let pageNum = 0;

    while (yOffset < imgH) {
        pageNum++;
        if (pageNum > 1) doc.addPage();

        const thisSliceH = Math.min(sliceH, imgH - yOffset);

        // Draw a slice of the canvas for this page
        const srcYpx = (yOffset / imgH) * canvas.height;
        const sliceHpx = Math.ceil((thisSliceH / imgH) * canvas.height);

        const sliceCanvas = document.createElement('canvas');
        sliceCanvas.width = canvas.width;
        sliceCanvas.height = sliceHpx;
        const ctx = sliceCanvas.getContext('2d')!;
        ctx.drawImage(canvas, 0, -srcYpx);

        doc.addImage(sliceCanvas.toDataURL('image/png'), 'PNG', margin, margin, contentW, thisSliceH);

        yOffset += thisSliceH;
    }

    // Footer — ASCII only so jsPDF renders it correctly
    const total = (doc as any).internal.getNumberOfPages();
    for (let i = 1; i <= total; i++) {
        doc.setPage(i);
        doc.setFontSize(7);
        doc.setTextColor(160, 160, 160);
        doc.text(`Trang ${i} / ${total}`, pageW / 2, pageH - 3, { align: 'center' });
    }

    doc.save(filename);
}

export async function exportAdvisorPDF(element: HTMLElement) {
    await exportElementToPDF(
        element,
        `bao-cao-cvht-${new Date().toISOString().slice(0, 10)}.pdf`,
    );
}

export async function exportLecturerPDF(element: HTMLElement, termName?: string) {
    const suffix = termName ? `-${termName.replace(/\s+/g, '-')}` : '';
    await exportElementToPDF(
        element,
        `bao-cao-giang-day${suffix}-${new Date().toISOString().slice(0, 10)}.pdf`,
    );
}
