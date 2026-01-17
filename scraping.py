import requests
from bs4 import BeautifulSoup
import re
import csv
import pandas as pd

# تمام الأول حنعرّف المكتبات، مكتبة ريكويست؛ عشان نفتح منها صفحات الويب ونقدر إننا نحمل منها محتوى، مكتبة بيوتفل دي المكتبة اللي بتساعدنا إننا نحلل الصفحات بتاعة إتش تي إم إل؛ عشان نقدر نستخرج البيانات اللي إحنا عايزنها، مثلًا لو إحنا عايزين كل العناوين أو الرواتب كلها من الصفحات، ثم مكتبة ري دي بتساعدنا إننا نجمع الحاجات المتكررة، زي الأرقام لو عايزين نجيبها كلها، مكتبة سي إس في؛ عشان الفايلات بتاعة إكسيل، ومكتبة بانداي؛ عشان نقدر نعالج منها البيانات في داتا فريم.


jobs_details = []
page_NO = 0

# عملنا الأول ليست؛ عشان نخزن كل بيانات الوظائف اللي عايزين نجيبها، ثم عملنا متغيّر عادي؛ عشان نعرف إحنا في صفحة كام وبنجمّع منين، وبدأنا الأول بصفحة صفر وحنقد نزيد كل شوية مع كل صفحة.


MAX_PAGES = 3
print(f"Starting web scraping for {MAX_PAGES} pages...")

#اخترنا هنا إن أعلى عدد صفحات عايزين نجيب منهم هم حيكونوا تلاتة، وهو رقم ثابت كونستانت مش متغيّر.


for i in range(MAX_PAGES):

    #طيب عملنا حلقة؛ بنفس رقم ماكس بيدج؛ عشان تعدّي نفس العمليّات دي على كل التلات صفحات ونجمّع داتا من التلات صفحات.

    url = f'https://forasna.com/%D9%88%D8%B8%D8%A7%D8%A6%D9%81-%D8%AE%D8%A7%D9%84%D9%8A%D8%A9?start={page_NO}'

    #تمام جبنا رابط الصفحة، وبدأنا نشتغل، حطّيناها في متغيّر طبيعي؛ وزوّدناله في الآخر الفاريبول نمبر بادج، عشان تتغيّر الصفحة ورقمها تلقائي منضطرش كل شوية نعيد إننا نحط لكل صفحة رابطها.

    try:
        page = requests.get(url, timeout=10)
        page.raise_for_status() 

        #الأول بدأنا بتراي، وعملنا إنه لو البيدج قعدت أكتر من عشر ثوانِ من غير أي استجابة يوقف العملية، والناتج اللي هو بيدج بيكون محتوى الصفحة؛ فبيدج دوت رايز فور ستاتس، ده بيشوف لو الصفحة مش موجودة أو فيها حاجة حيطلعلنا إيرور منه.

    except requests.exceptions.RequestException as e:
        print(f"Error fetching page {page_NO}: {e}")
        break
    
    #إكسبت هي اللي بتاخد أي خطأ حصل من الصفحة لو كان موجود، ثم بتقوم طابعة رسالة خطأ بالخطأ اللي حصل، وبعديها بتقوم قافلة البرنامج ببريك.


    soup = BeautifulSoup(page.content, 'lxml')

    #  هنا بنحوّل محتوى الصفحة الخام اللي معمول من إتش تي إم إل لكائن اسمه بيوتيفول، نقدر إننا نجيب منه البيانات بكل سهولة، إل إكس إم إل، ده زي بارزر وهو طريقة لمعالجة الإتش تي إم إل بسرعة وكفاءة.

    job_cards = soup.find_all('div', attrs={'class': 'col-md-10 col-sm-12 col-xs-12 item-details'})

# الدالة بتساعدنا إننا نجسي كل كلاس أو كل كونتينر بيكون فيه الوظائف؛ عشان نجمع كل الوظائف اللي عندنا.

    if not job_cards:
        print(f"No job cards found on page {page_NO}. Stopping.")
        break
        
        #الدالة دي بتقول إنه لو ملقيناش أي حاجة من نوع ديف، يعني مفيش ولا كلاس أو ولا وظيفة يبقى وقف البرنامج


    for job_card in job_cards:
        job_title = job_card.find('h2', {'class': 'job-title'}).get_text(strip=True) if job_card.find('h2', {'class': 'job-title'}) else None
        company = job_card.find('span', {'class': 'company-name'}).get_text(strip=True) if job_card.find('span', {'class': 'company-name'}) else None
        location = job_card.find('span', {'class': 'location'}).get_text(strip=True) if job_card.find('span', {'class': 'location'}) else None
        time_posted = job_card.find('time', {'class': 'time1 job-date'}).get_text(strip=True) if job_card.find('time', {'class': 'time1 job-date'}) else None

        # تمام هنا في الحلقة دي بعد ما جبنا كل حاجة عبارة عن ديف يبقى هي كلاس أو كونتينر، يبقى  حنشتغل على عنوان الوظيقة والشركة وموقعها، والوقت اللي عدّا على الإعلان بتاع الوظيفة دي 

        job_details_div = job_card.find('div', {'class': 'job-details'})
        job_details_spans = job_details_div.find_all('span') if job_details_div else []
        job_details_a = job_details_div.find_all('a') if job_details_div else []

        # ثم هنا بنشوف تفاصيل الوظيفة دي، وبعديها بنشوف لو الديف، ثم الاسبان؛ عشان نستخرج التفاصيل دي ولو ملقيناش ديف يبقى حنرجّع قايمة فاضية؛ عشان ميدّيش إيرور، والكود التلات نفس الفكرة بس هنا بنحاول إننا نشوف الروابط الفرعية لو كانت موجودة جوا الديف؛ عشان أحيانًا بيكون فيها تفاصيل.

        job_type = job_details_a[-3].get_text(strip=True) if len(job_details_a) >= 3 else None

        # هنا بقى بنجيب تالت رابط من الروابط كلها؛ عشان لو مش لاقيين نوع الوظيفة نقوم مرجّعين نال.

        if job_type not in ["يوم كامل", "نصف يوم", "عمل حر", "عمل من المنزل"]:
            job_type = None

            # جبنا جوب تايب اللي جبناه من الآي؛ عشان نشوف لو من ضمن القائمة دي ولا لأ، لو مش منضمنها يبقى حنعتبره نون ومش حناخده.

        experience_spans = job_card.contents[9].div.find_all("span", string=re.compile("خبر[هة]", re.I)) if len(job_card.contents) > 9 and hasattr(job_card.contents[9], "div") else []
        experience = experience_spans[0].text.strip() if experience_spans else None

        # الكود ده عملناه؛ عشان نجيب سنوات الخبرة من الوظيفة، الكود الأول بيدوّر على أي سبان بيكون فيه كلمة خبرة أو خبره، وبعديها بيكرر العملية دي من غير ما يكون عنده أي مشكلة مع حساسية الحروف وده بسبب الري دوت آي، ثم بيحفظ الكلام ده كله، ثم بنحاول ننضف النص من الفراغات على قد ما نقدر؛ وإحنا بنجمع الداتا من الموقع.

        empty_positions = None
        if job_details_spans and len(job_details_spans) >= 3:
            numbers = re.findall(r'\d+', job_details_spans[-3].get_text(strip=True))
            if numbers:
                empty_positions = int(numbers[0])

# هنا بنحاول نعرف عدد الوظائف الفارغية، بناخد تالت عنصر بس من النهاية من سبان ديتالز جوب؛ وده لاعتقادنا إن الوظائف دي هي اللي بتكون فاضية؛ عشان في الآخر، ثم بنجيب الأرقام اللي لقيناها؛ عشان نحوّلها لإنت ونخزنها في إمبتي بوزيشنز، لو ملقيناش حاجة بنحط الحاجات بنل وخلاص.

        job_status = job_details_spans[-1].get_text(strip=True) if job_details_spans else None

        # السطر ده؛ عشان نعرف حالة الوظيفة الحالية، بنقوم جايبين السبان اللستة دي ونشوف آخر حاجة فيها؛ لأنها غالبًا بتكون حالة الوظيفة، وبعديها بنشيل اي فراغات من النص عن طريق جيت تيكست، ولو ملقيناش أي حاجة في السبانز بنخلّيها بنل وخلاص.

        salary_path = job_card.contents[11].find_all('span') if len(job_card.contents) > 11 and hasattr(job_card.contents[11], "find_all") else []
        salary = salary_path[1].text.strip() if len(salary_path) > 1 else None
        
        #  أول سطر بنروح للعنصر الاتناشر، وده غالبًا في الاسبان بيكون معلومات الراتب؛ ثم بنمشّيه على كل سبان، وبعديها بنقوم واخدين تاني سبان؛ لأنه هو غالبًا اللي فيه النص الحقيقي للراتب، والأول غالبًا بيكون فيه عنوان، وبعديها بننضف الفراغات بتيكشت دوت ستريب، ثم لو ملقيناش سبان، بنحط السالري بنون.


        Career_sector = job_details_a[-2].text.strip() if len(job_details_a) >= 2 else None
        
        # الجزء ده؛ عشان نعرف الكارير، بنروح للعنصر اللي قبل الأخير وبيكون غالبًا فيه اسم القطاع، بنشيل منه الفراغات، ولو ملقيناش بنساويه بنون.

        jobs_details.append({
            "title": job_title,
            "company": company,
            "location": location,
            "job type": job_type,
            "job status": job_status,
            "experience": experience,
            "Feild": Career_sector,
            "salary": salary,
            "Empty Positions": empty_positions,
            "post time": time_posted
        })

        # بنجمع هنا كل حاجة عن الوظيفة في الليست دي، وده كل اللي جمعناه.

    page_NO += 20
    print(f"Scraped page {i+1} (Start index {page_NO})")

        # بنزوّد رقم الصفحة عشرين مرة؛ لأن كل صفحة بيكون فيها حوالي عشرين وظيفة، ثم بنطبع رسالة إن السكرابينغ شغّال.


keys = jobs_details[0].keys() if jobs_details else []

# بناخد أول أسامي للمفاتيح؛ عشان تبقى عواميد في الفايل، ولو مفيش أي وظائف نعملها فاضية؛ عشان ميعملش إيرور.

with open("C://Users//aotha//OneDrive//Python/jobs_details.csv", mode="w", newline="", encoding="utf-8") as output_file:
    Dict_writer = csv.DictWriter(output_file, keys)
    Dict_writer.writeheader()
    Dict_writer.writerows(jobs_details)

print("Jobs details written to CSV")

# بنقوم فاتحين ملف؛ عشان ندخّل فيه الداتا.. ثم بنعمل زي كاتب لينا يشتغل مع الديكشنري؛ عشان ياخد الأعمدة منه، بنكتب أسماء الأعمدة