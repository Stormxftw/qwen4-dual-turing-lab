(function(){
  const KEY='tickets';
  let tickets=JSON.parse(localStorage.getItem(KEY)||'[]');
  let editId=null;

  const $=id=>document.getElementById(id);
  const form=$('ticket-form');
  const customer=$('customer');
  const device=$('device');
  const price=$('price');
  const status=$('status');
  const save=$('save');
  const cancel=$('cancel');
  const search=$('search');
  const filter=$('filter');
  const count=$('count');
  const total=$('total');
  const list=$('tickets');
  const empty=$('empty');
  const formTitle=$('form-title');

  function persist(){localStorage.setItem(KEY,JSON.stringify(tickets));}

  function render(){
    const q=search.value.toLowerCase();
    const f=filter.value;
    const filtered=tickets.filter(t=>{
      const matchQ=!q||t.customer.toLowerCase().includes(q)||t.device.toLowerCase().includes(q);
      const matchF=f==='All'||t.status===f;
      return matchQ&&matchF;
    });
    list.innerHTML='';
    filtered.forEach(t=>{
      const div=document.createElement('div');
      div.className='ticket';
      div.innerHTML=`<div class="ticket-info"><strong>${esc(t.customer)}</strong> — ${esc(t.device)}</div><div class="ticket-meta"><span class="ticket-price">$${(t.price/100).toFixed(2)}</span><span class="ticket-status status-${t.status.toLowerCase()}">${t.status}</span></div><div class="ticket-actions"><button class="edit" data-id="${t.id}" aria-label="Edit ticket for ${esc(t.customer)}">Edit</button><button class="delete" data-id="${t.id}" aria-label="Delete ticket for ${esc(t.customer)}">Delete</button></div>`;
      list.appendChild(div);
    });
    empty.classList.toggle('hidden',filtered.length>0);
    count.textContent=tickets.length;
    const sum=tickets.reduce((a,t)=>a+t.price,0);
    total.textContent='$'+(sum/100).toFixed(2);
  }

  function esc(s){const d=document.createElement('div');d.textContent=s;return d.innerHTML.replace(/"/g,'&quot;').replace(/'/g,'&#39;').replace(/</g,'&lt;').replace(/>/g,'&gt;');}

  function resetForm(){
    form.reset();
    editId=null;
    save.textContent='Save';
    cancel.classList.add('hidden');
    formTitle.textContent='Add Ticket';
  }

  form.addEventListener('submit',e=>{
    e.preventDefault();
    const c=customer.value.trim();
    const d=device.value.trim();
    const p=parseFloat(price.value);
    if(!c||!d||isNaN(p)||p<0){return;}
    const cents=Math.round(p*100);
    if(editId!==null){
      const t=tickets.find(t=>t.id===editId);
      if(t){t.customer=c;t.device=d;t.price=cents;t.status=status.value;}
    }else{
      tickets.push({id:Date.now(),customer:c,device:d,price:cents,status:status.value});
    }
    persist();
    resetForm();
    render();
  });

  cancel.addEventListener('click',resetForm);

  list.addEventListener('click',e=>{
    const btn=e.target.closest('button');
    if(!btn)return;
    const id=Number(btn.dataset.id);
    if(btn.classList.contains('delete')){
      tickets=tickets.filter(t=>t.id!==id);
      if(editId===id)resetForm();
      persist();render();
    }else if(btn.classList.contains('edit')){
      const t=tickets.find(t=>t.id===id);
      if(t){
        editId=id;
        customer.value=t.customer;
        device.value=t.device;
        price.value=(t.price/100).toFixed(2);
        status.value=t.status;
        save.textContent='Update';
        cancel.classList.remove('hidden');
        formTitle.textContent='Edit Ticket';
        customer.focus();
      }
    }
  });

  search.addEventListener('input',render);
  filter.addEventListener('change',render);

  render();
})();
