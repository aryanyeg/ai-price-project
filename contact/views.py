from django.shortcuts import render, redirect
from site_setting.models import SiteSetting
from contact.forms import ContactForm


def contact_us(request):
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('home_url')
    form = ContactForm()
    setting = SiteSetting.objects.filter(is_default_setting=True).first()
    context = {
        'form': form,
        'setting': setting,
    }
    return render(request, 'contact/contact_us.html', context)
