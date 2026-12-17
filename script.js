
function chooseMode(mode) {
    const manualSection = document.getElementById("manualSection");
    const photoSection = document.getElementById("photoSection");
    const result = document.getElementById("result");

    manualSection.hidden = mode !== "write";
    photoSection.hidden = mode !== "photo";

    result.innerText = "ستظهر بيانات التحليل هنا";
}

function saveManualReport() {
    const manualReport = document.getElementById("manualReport");
    const result = document.getElementById("result");

    const reportText = manualReport.value.trim();

    if (!reportText) {
        result.innerText = "من فضلك اكتب بيانات التحليل أولاً";
        return;
    }

    result.innerText =
        "البيانات التي أدخلتها:\n\n" +
        reportText +
        "\n\nتم إدخال البيانات يدوياً. يرجى مراجعتها مع التقرير الأصلي واستشارة الطبيب لتفسيرها.";
}

async function readReport() {
    const imageInput = document.getElementById("reportImage");
    const result = document.getElementById("result");
    const readButton = document.querySelector("#photoSection button");

    if (!imageInput.files.length) {
        result.innerText = "من فضلك اختر صورة التحليل أولاً";
        return;
    }

    const image = imageInput.files[0];

    // التأكد من نوع الصورة
    if (!["image/png", "image/jpeg"].includes(image.type)) {
        result.innerText = "من فضلك اختر صورة بصيغة PNG أو JPG";
        return;
    }

    // التأكد من حجم الصورة
    const maxSize = 5 * 1024 * 1024;

    if (image.size > maxSize) {
        result.innerText = "حجم الصورة كبير. الحد الأقصى المسموح به 5 ميجابايت.";
        return;
    }

    // منع الضغط المتكرر
    if (readButton) {
        readButton.disabled = true;
        readButton.innerText = "جاري القراءة...";
    }

    result.innerText = "جاري قراءة صورة التحليل، انتظر قليلاً...";

    let worker;

    try {
        if (typeof Tesseract === "undefined") {
            throw new Error("تعذر تحميل مكتبة قراءة الصور. تأكد من اتصال الإنترنت.");
        }

        worker = await Tesseract.createWorker("ara+eng");

        const { data } = await worker.recognize(image);

        if (!data.text || !data.text.trim()) {
            result.innerText =
                "لم يتم العثور على نص واضح في الصورة. حاول استخدام صورة أوضح.";
            return;
        }

        result.innerText =
            "النص المستخرج من التحليل:\n\n" +
            data.text +
            "\n\nيرجى مراجعة الأرقام والوحدات مع التقرير الأصلي. هذه قراءة آلية وليست تشخيصاً طبياً.";

    } catch (error) {
        console.error(error);

        result.innerText =
            "حصل خطأ أثناء قراءة الصورة. تأكد من اتصال الإنترنت وحاول مرة أخرى.";

    } finally {
        if (worker) {
            try {
                await worker.terminate();
            } catch (error) {
                console.error("Worker termination error:", error);
            }
        }

        if (readButton) {
            readButton.disabled = false;
            readButton.innerText = "قراءة الصورة";
        }
    }
}
