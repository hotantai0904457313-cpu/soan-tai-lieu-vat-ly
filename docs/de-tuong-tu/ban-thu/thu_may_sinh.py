# -*- coding: utf-8 -*-
"""Bản thử (KHÔNG phải mã của app): khuôn JSON + chọn số bằng mã + kiểm hai cách + vẽ hình + đọc ngược hình."""
import sys; sys.dont_write_bytecode=True
import itertools, math, random, json, re, time
from fractions import Fraction as Fr
import os, tempfile
APP=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..'))
OUT=tempfile.mkdtemp(prefix='de-tuong-tu-').replace(os.sep,'/')+'/'      # hình thử ra thư mục tạm
sys.path.insert(0,APP+'/skill/tong-hop-de-on/scripts')
from th_xuat import tinh          # bộ tính an toàn đã có trong dự án

def gon(x,n=10): return float(f'{x:.{n}g}')
def cs(x):                         # số chữ số có nghĩa cần để viết đúng x
    s=f'{gon(x,9):e}'.split('e')[0].replace('-','').replace('.','').rstrip('0'); return max(1,len(s))
def vn(x):
    x=gon(x,9); s=f'{x:.9f}'.rstrip('0').rstrip('.') if 1e-3<=abs(x)<1e5 or x==0 else None
    if s is None:
        e=math.floor(math.log10(abs(x))); m=gon(x/10**e,9); return f'{vn(m)}.10^{{{e}}}'
    return s.replace('.',',')
def chay(bt,env):                  # đưa biến vào bộ tính bằng cách gán trước
    dau=';'.join(f'{k}={v!r}' for k,v in env.items()); return tinh(dau+';'+bt)

KHO={ # đại lượng → (nhỏ nhất, lớn nhất, đơn vị SI, nguồn)
 'dien_tich_qua_cau_R1cm':(1e-9,33e-9,'C','k|q|/R² ≤ 3 MV/m (OpenStax bảng 8.1), R = 1 cm'),
 'khoang_cach_tren_ban':(0.02,0.5,'m','thí nghiệm trên bàn (ước lượng)'),
 'luc_dien_do_duoc':(1e-7,1e-1,'N','suy từ hai dòng trên'),
 'chieu_dai_con_lac_don':(0.2,2.0,'m','thí nghiệm lớp học (ước lượng)'),
 'bien_do_goc_con_lac':(0,math.radians(10),'rad','điều kiện dao động điều hoà của con lắc đơn'),
}
def trong(ten,x): a,b,*_=KHO[ten]; return a-1e-15<=x<=b*(1+1e-9)

def duyet(k):
    ten=[b['ten'] for b in k['bien']]; ds=[]; n=0
    for bo in itertools.product(*[b['gia_tri'] for b in k['bien']]):
        n+=1; env=dict(zip(ten,bo)); 
        for t,bt in k.get('suy_ra',{}).items(): env[t]=gon(chay(bt,env))
        if not all(chay(r,env) for r in k['rang_buoc']): continue
        if not all(trong(d,chay(bt,env)) for d,bt in k['thuc_te']): continue
        if any(cs(chay(bt,env))>m for bt,m in k['tron']): continue
        if sum(env[b['ten']]!=b['goc'] for b in k['bien'])<k['khac_it_nhat']: continue
        ds.append(env)
    return n,ds
def goc(k):
    env={b['ten']:b['goc'] for b in k['bien']}
    for t,bt in k.get('suy_ra',{}).items(): env[t]=gon(chay(bt,env))
    return env
def lap(mau,env): return re.sub(r'\{\{(\w+)\}\}',lambda m:vn(env[m.group(1)]),mau)

# ── Khuôn 1: Bài 16, Ví dụ 2 Dạng 1 (trắc nghiệm, mỗi phương án nhiễu = một lỗi)
K1={'bien':[{'ten':'r','goc':15,'gia_tri':[8,10,12,15,16,18,20,24,25,30]},
            {'ten':'F4','goc':1.8,'gia_tri':[gon(i/10) for i in range(5,61)]},   # F tính theo 10⁻⁴ N
            {'ten':'n','goc':3,'gia_tri':[1.5,2,2.5,3,4,5]}],
 'suy_ra':{'F4b':'F4*n*n','r2':'r/n','x':'r-r/n','q':'sqrt(F4*1e-4*(r/100)**2/9e9)'},
 'rang_buoc':['abs(r2-x)>=1','x>=2','r2>=2'],
 'thuc_te':[('dien_tich_qua_cau_R1cm','q'),('khoang_cach_tren_ban','r2/100'),('luc_dien_do_duoc','F4b*1e-4')],
 'tron':[('r2',2),('x',2),('F4b',3)],'khac_it_nhat':2}
DE1="Hai điện tích điểm q1, q2 đặt tại P và Q cách nhau {{r}} cm trong không khí, đẩy nhau bằng lực có độ lớn F = {{F4}}.10^{-4} N. Giữ nguyên vị trí q1, để lực đẩy có độ lớn F' = {{F4b}}.10^{-4} N thì phải dịch chuyển q2 một đoạn"
PA1=['{{x}} cm tiến lại gần q1.','{{r2}} cm tiến lại gần q1.','{{x}} cm tiến ra xa q1.','{{r2}} cm tiến ra xa q1.']
# ── Khuôn 2: Bài 16, Đúng–Sai câu 2 (từng ý có biểu thức đúng/sai)
K2={'bien':[{'ten':'a','goc':3.2,'gia_tri':[gon(1.6*i) for i in range(1,13)]},      # nC, bội của 1,6 → số electron tròn
            {'ten':'b','goc':4.8,'gia_tri':[gon(1.6*i) for i in range(1,13)]},
            {'ten':'r','goc':15,'gia_tri':[5,6,8,10,12,15,18,20]},
            {'ten':'eps','goc':2,'gia_tri':[2]}],
 'suy_ra':{'n1':'a/1.6','n2':'b/1.6','qs':'(a-b)/2','qsd':'abs(a-b)/2','F':'9e9*(qs*1e-9)**2/(eps*(r/100)**2)'},
 'rang_buoc':['a<b','qsd>=0.5'],
 'thuc_te':[('dien_tich_qua_cau_R1cm','a*1e-9'),('dien_tich_qua_cau_R1cm','b*1e-9'),('dien_tich_qua_cau_R1cm','qsd*1e-9'),('khoang_cach_tren_ban','r/100')],
 'tron':[('F',3),('qsd',2)],'khac_it_nhat':3}
Y2=[('Quả cầu q1 thiếu {{n1}}.10^{10} electron.',True),('Quả cầu q2 thừa {{n2}}.10^{10} electron.',True),
    ('Sau khi tiếp xúc, điện tích mỗi quả cầu là {{qsd}}.10^{-9} C.',False),
    ('Sau khi tiếp xúc, đặt chúng cách nhau {{r}} cm trong dầu hoả có ε = {{eps}} thì lực tương tác bằng {{F}} N.',True)]
# ── Khuôn 3: đồ thị a–x của con lắc đơn (đề dao động N2-III-04), số liệu nằm TRONG hình
K3={'bien':[{'ten':'w','goc':5,'gia_tri':[2.5,3,3.5,4,4.5,5,5.5,6,6.5,7]},{'ten':'A','goc':8,'gia_tri':[2,2.5,3,4,5,6,8,10,12]}],
 'suy_ra':{'am':'w*w*A/100','f':'w/2','l':'9.8/w**2','goc_lech':'(A/100)/(9.8/w**2)'},
 'rang_buoc':['am>=0.2'],
 'thuc_te':[('chieu_dai_con_lac_don','l'),('bien_do_goc_con_lac','goc_lech')],
 'tron':[('am',2),('f',2)],'khac_it_nhat':2}

def ve_ax(env,fn):
    from matplotlib.figure import Figure
    A,am=env['A'],env['am']; f=Figure(figsize=(4.6,2.8),dpi=200); ax=f.add_axes([.03,.05,.94,.9])
    X,Y=A*1.18,am*1.35
    ax.set_xlim(-X,X); ax.set_ylim(-Y,Y); ax.axis('off')
    tx=[A*i/4 for i in range(-4,5)]; ty=[am*i/2 for i in range(-2,3)]
    for x in tx: ax.plot([x,x],[-am,am],color='#bbb',lw=.6,ls='--',zorder=0)
    for y in ty: ax.plot([-A,A],[y,y],color='#bbb',lw=.6,ls='--',zorder=0)
    for a,b in (((X,0),(-X,0)),((0,Y),(0,-Y))): ax.annotate('',xy=a,xytext=b,arrowprops=dict(arrowstyle='-|>',lw=1,color='k'))
    ax.plot([-A,A],[am,-am],color='#1B3A6B',lw=2)
    F=dict(fontfamily='Times New Roman',fontsize=11,zorder=5,bbox=dict(facecolor='white',edgecolor='none',pad=.6))
    for x in tx:
        if x and (round(x/A*4)%2==0): ax.text(x,-am*.06,vn(x).replace('-','−'),ha='center',va='top',**F)
    for y in ty:
        if y: ax.text(-A*.035,y,vn(y).replace('-','−'),ha='right',va='center',**F)
    ax.text(A*.03,Y*.93,'a (m/s²)',ha='left',**F); ax.text(X,am*.08,'x (cm)',ha='right',**F); ax.text(-A*.02,-am*.05,'O',ha='right',va='top',**F)
    f.savefig(fn)
    # đọc ngược: tìm điểm ảnh màu đường biểu diễn rồi khớp hệ số góc
    import numpy as np; from PIL import Image
    im=np.asarray(Image.open(fn).convert('RGB')).astype(int); h=im.shape[0]
    m=(abs(im[:,:,0]-0x1B)<12)&(abs(im[:,:,1]-0x3A)<12)&(abs(im[:,:,2]-0x6B)<12); yy,xx=np.nonzero(m)
    p=ax.transData.inverted().transform(np.c_[xx+.5,h-yy-.5]); hs=np.polyfit(p[:,0],p[:,1],1)[0]
    return math.sqrt(-hs*100)      # ω đọc từ hình

def ve_luc(q1,q2,q3,AC,BC,fn):     # hình vectơ kiểu câu Đúng–Sai 7 (góc C vuông)
    from matplotlib.figure import Figure
    F1=9e9*abs(q1*q3)*1e-18/(AC/100)**2; F2=9e9*abs(q2*q3)*1e-18/(BC/100)**2
    f=Figure(figsize=(4,2.8),dpi=200); ax=f.add_axes([0,0,1,1]); ax.set_aspect('equal'); ax.axis('off')
    A,B,C=(0,AC),(-BC,0),(0,0); s=0.62*AC/max(F1,F2)
    d1=1 if q1*q3<0 else -1; d2=1 if q2*q3>0 else -1     # hút về A / đẩy xa B
    v1,v2=(0,d1*F1*s),(d2*F2*s,0); v=(v2[0],v1[1])
    for P,Q in ((A,B),(A,C),(B,C)): ax.plot(*zip(P,Q),'k--',lw=1)
    for u,w in (((v1),v),((v2),v)): ax.plot(*zip(u,w),color='#777',ls='--',lw=.8)
    T=dict(fontsize=12)
    for u,t,c,o in ((v1,r'$\vec{F}_1$','#A3324A',(-1.2,.2)),(v2,r'$\vec{F}_2$','#1B3A6B',(.2,-1.1)),(v,r'$\vec{F}$','k',(.3,.3))):
        ax.annotate('',xy=u,xytext=C,arrowprops=dict(arrowstyle='-|>',lw=2,color=c,shrinkA=0,shrinkB=0)); ax.text(u[0]+o[0],u[1]+o[1],t,**T)
    dau=lambda q:'+' if q>0 else '−'
    for P,t,o in ((A,f'A ({dau(q1)})',(.4,.2)),(B,f'B ({dau(q2)})',(-.6,-1.2)),(C,f'C ({dau(q3)})',(-2.2,-1.2))):
        ax.plot(*P,'ko',ms=5); ax.text(P[0]+o[0],P[1]+o[1],t,**T)
    ax.set_xlim(-BC-1.5,max(v[0],0)+2.2); ax.set_ylim(-1.8,AC+1.4); f.savefig(fn)
    return F1,F2,math.hypot(F1,F2)

if __name__=='__main__':
    kq={}
    for ten,k in (('K1',K1),('K2',K2),('K3',K3)):
        t=time.time(); n,ds=duyet(k); kq[ten]=ds
        g=goc(k); print(ten,'thử',n,'bộ, đạt',len(ds),f'{time.time()-t:.1f}s','| số gốc có đạt "thực tế":',all(trong(d,chay(b,g)) for d,b in k['thuc_te']),{x:vn(v) for x,v in g.items()})
    # tái tạo đề gốc
    g=goc(K1); print('GỐC 1:',lap(DE1,g),[lap(p,g) for p in PA1])
    # câu mới 1
    e=next(x for x in kq['K1'] if x['r']==18 and x['n']==3 and x['F4']==1.2); print('MỚI 1:',lap(DE1,e),[lap(p,e) for p in PA1],'q =',e['q'])
    # kiểm lần hai: tính thẳng bằng Coulomb với phân số
    k=Fr(9*10**9); qq=Fr(12,10**5)*Fr(18,100)**2/k; r2=Fr(18,100)-Fr(12,100); assert k*qq/r2**2==Fr(108,10**5); print('  kiểm hai: F(6 cm) =',float(k*qq/r2**2))
    # câu mới 2
    e=next(x for x in kq['K2'] if x['a']==4.8 and x['b']==8 and x['r']==12); print('MỚI 2:',{x:vn(v) for x,v in e.items()}); [print('   ',lap(t,e),d) for t,d in Y2]
    a,b=Fr(48,10**10),-Fr(80,10**10); ee=Fr(16,10**20); s=(a+b)/2; F=k*s*s/(2*Fr(12,100)**2)
    assert a/ee==3*10**10 and -b/ee==5*10**10 and s==-Fr(16,10**10) and F==Fr(8,10**7); print('  kiểm hai:',float(a/ee),float(-b/ee),float(s),float(F))
    # câu mới 3
    e=next(x for x in kq['K3'] if x['w']==3 and x['A']==10); print('MỚI 3:',{x:vn(v) for x,v in e.items()},'góc lệch',math.degrees(e['goc_lech']))
    w=ve_ax(e,OUT+'vd3-do-thi-a-x.png'); print('  đọc ngược từ hình: ω =',w,'→ f =',w/2,'/π Hz')
    sai=[abs(ve_ax(x,OUT+'_t.png')/x['w']-1) for x in kq['K3'][:20]]; print('  đọc ngược 20 bộ: lệch lớn nhất',max(sai))
    print('GỐC câu lực:',ve_luc(-3000,8000,2000,12,16,OUT+'_t.png'),'MỚI:',ve_luc(-9,32,20,9,12,OUT+'vd-hinh-vecto.png'))
    # soát vị trí đáp án khi xếp theo độ lớn (bài học R/exams)
    from collections import Counter
    print('K1 đáp án đúng x so với r2:',Counter('x>r2' if x['x']>x['r2'] else 'x<r2' for x in kq['K1']), Counter(x['n'] for x in kq['K1']))
    print('K3 các bộ:',[(x['w'],x['A'],x['am'],x['f'],round(x['l'],2)) for x in kq['K3']])
    # cùng hạt giống ra cùng kết quả
    assert [random.Random(7).choice(kq['K1']) for _ in range(3)][0]==random.Random(7).choice(kq['K1'])
    print('cỡ khuôn JSON (ký tự):',[len(json.dumps(k,ensure_ascii=False)) for k in (K1,K2,K3)])
