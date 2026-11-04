// Browser tests open optional quiz settings through the native disclosure.
async function customize(page){
  const details=page.locator('[data-r=customize]');
  if(await details.count() && await details.getAttribute('open')===null)
    await details.locator('summary').click();
}
module.exports={customize};
