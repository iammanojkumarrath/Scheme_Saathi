"""Shared Figma and offline preview destinations. Coordinates in source pixels."""
names=['Home','Location','About you','Income','Review answers','Loading','Matches','Scheme details','Source status','Empty matches','Connection error','Sign in','Password reset']
keys='home questions question-about question-income review-answers loading-results results details source-status empty-results connection-error optional-login password-reset'.split()
anchors=[
 ['Check schemes','Students','Farmers'],['Where are you looking for support','Where do you live'],['A little about you'],['Which income range','Household income'],['Review your answers'],['Finding possible'],['Possible matches for you','Possible support'],['Who it may be for'],['Check the official source before applying','Official source unavailable'],['No possible matches yet','No matches found'],['We couldn’t load','We could not load'],['Welcome back'],['Reset your password']]
def links(m):
    groups=[[] for _ in range(13)]
    def add(i,j,label,*box):
        groups[i-1].append([j,label,*box])
    def full(i,j,label,y):add(i,j,label,24,y,342,52)
    if m:
        add(1,12,'Sign in',282,725,88,48)
        full(1,2,'Check schemes',274)
        full(1,7,'Search',381)
        for i,c in enumerate(['Students','Farmers','Jobs','Housing']):
            add(1,7,c,24+178*(i%2),449+83*(i//2),164,70)
        for i,j in [(2,1),(3,2),(4,3),(5,4),(6,5),(7,1),(8,7),(9,8),(10,7),(11,5),(12,1),(13,12)]:
            add(i,j,'Back to '+names[j-1],14,76,270,48)
        for i in [2,3,4]:
            full(i,i+1,'Continue',682);full(i,i+1,'Skip for now',744)
        for i,dest in enumerate([2,2,3,3,4]):add(5,dest,'Edit '+['state','district','age','occupation','income'][i],294,292+72*i,72,66)
        full(5,6,'See possible matches',682);full(5,1,'Clear answers',744)
        full(6,5,'Back to answers',708)
        add(7,8,'View details',24,570,162,46);add(7,9,'Official source',197,570,169,46)
        add(7,5,'Review answers',18,666,265,48)
        full(8,9,'Check source status',674);add(8,5,'Review answers',16,769,205,48)
        full(9,8,'Back to details',686);full(9,7,'See other matches',748)
        full(10,5,'Change answers',570);full(10,7,'Clear all filters',636);full(10,1,'Back to home',720)
        full(11,6,'Try again',607);full(11,5,'Review answers',674)
        full(12,1,'Continue without account',258);add(12,13,'Forgot password',24,581,165,52)
        full(13,1,'Continue without account',738)
    else:
        add(1,12,'Sign in',1000,15,110,48)
        add(1,2,'Check schemes',105,383,192,54);add(1,7,'Search',105,600,1230,60)
        for i,c in enumerate(['Students','Farmers','Jobs','Housing']):add(1,7,c,105+i*307,675,296,83)
        for i,j in [(2,1),(3,2),(4,3),(5,4),(6,5),(7,1),(8,7),(9,8),(10,7),(11,5),(12,1),(13,12)]:
            add(i,j,'Back to '+names[j-1],93,94,244,50)
        for i in [2,3,4]:
            add(i,i-1,'Back',495 if i==2 else 145,720,120,52)
            add(i,i+1,'Continue',1174 if i==2 else 1194,720,132,52)
            add(i,i+1,'Skip',1090,720,84 if i==2 else 103,52)
        for i,dest in enumerate([2,2,3,3,4]):add(5,dest,'Edit '+['state','district','age','occupation','income'][i],626+575*(i%2),400+87*(i//2),65,48)
        add(5,6,'See possible matches',1075,724,220,48);add(5,1,'Clear answers',145,724,160,48)
        add(7,5,'Change answers',1140,95,134,48);add(7,1,'Start over',1276,95,100,48)
        for i in range(4):
            x,y=105+630*(i%2),336+240*(i//2)
            add(7,8,'View example details '+str(i+1),x+12,y+194,145,44)
            add(7,9,'Source information '+str(i+1),x+388,y+194,198,44)
        add(8,9,'Official source status',938,344,370,46);add(8,5,'Review my answers',912,598,423,48)
        add(9,8,'Back to details',145,646,200,48)
        add(10,5,'Change answers',518,544,180,50);add(10,7,'Clear all filters',717,544,205,50)
        add(11,6,'Try again',562,536,150,50);add(11,5,'Go back',731,536,150,50)
        add(12,1,'Continue without account',795,541,493,54);add(12,13,'Forgot password',134,614,185,44)
    return groups

def inventory():
    return [dict(num=i+1,key=k,name=f'{i+1:02} — {names[i]} — '+('Mobile' if m else 'Desktop'),mobile=m,markers=anchors[i],links=targets[i],w=390 if m else 1440,h=844 if m else 900) for m,targets in [(False,links(False)),(True,links(True))] for i,k in enumerate(keys)]
