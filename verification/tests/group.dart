import 'dart:convert';
import 'dart:typed_data';
import 'package:sodium/sodium_sumo.dart';
import 'crypto.dart';
import 'groups.dart';
import 'binding.dart';
import 'ratchet.dart';
final na=SodiumSumoInit.init() as SodiumSumo;
Account phone()=>Account.fromSeed(na,na.randombytes.buf(32));
void check(bool ok){if(!ok) throw StateError('consistency failure');}
Map<String,dynamic> copy(Map<String,dynamic> value)=>jsonDecode(jsonEncode(value));
final keys=List.generate(32,(_)=>phone());
Group make(int n,int me,{int gone=0,bool full=false}){
  final g=Group(me:keys[me].id,name:full?'🌳'*40:'test');
  for(int i=0;i<n;i++){
    final p=keys[i];
    g.members[p.id]=Member(p.id,card:p.card,name:full?'🌳'*24:'member $i',role:i==0?Role.owner:Role.member,at:1800000000000+i,face:full?'a'*64:null);
  }
  for(int i=0;i<gone;i++){
    final id=IdCard.of(Uint8List(96)..[0]=i)!.id;
    g.members[id]=Member(id,role:Role.gone,at:1800000000100+i);
  }
  return g;
}
Map<String,dynamic> handoff(Group g, Account old,Account next){
 final prev=g.term;
 g.change(g.members[old.id]!,Role.member);
 g.change(g.members[next.id]!,Role.owner);
 g.term=++g.revision;
 final state=g.list();
 final sig=old.groupDecision(g.term,decision(prev,next.id,state));
 return {'from':old.id,'next':next.id,'rev':g.term,'prev':prev,'state':state,'proof':sig};
}
// Harness drives the group's real list application and signature API.
// It does not invoke the app's transport or Store.
bool accept(Group g,Map<String,dynamic> r){
 final owner=g.owner?.card, state=r['state'], rev=r['rev'],next=r['next'];
 if(owner==null||owner.id!=r['from']||g.term!=r['prev']||rev<=g.revision||
    state['term']!=rev||state['rev']!=rev||!includes(state,g.me))return false;
 if(!keys[2].validDecision(owner,rev,decision(g.term,next,state),r['proof']))return false;
 if(!g.take(owner.id,state,successor:next))return false;
 g.remember(r);
 return true;
}
int length(Map<String,dynamic> r)=>utf8.encode(jsonEncode({'v':15,'k':'pairs','id':'e'*32,'o':'transfer','rev':r['rev'],'transfer':r})).length;
void main(){
 final g=make(32,0,gone:80,full:true), member=make(32,2,gone:80,full:true);
 final largest=handoff(g,keys[0],keys[1]);
 check(length(largest)<=Ratchet.room+45056-4096);
 check(accept(member,copy(largest)));
 check(member.stamp==g.stamp);
 final sizes=<int>[];
 for(int n=3;n<=32;n++){
   final sender=make(n,0), receiver=make(n,2);
   final r=copy(handoff(sender,keys[0],keys[1]));
   sizes.add(length(r));
   for(final field in ['next','from','prev','rev','state']){
     final alternative=copy(r);
     if(field=='state'){alternative['state']['n']='another name';}
     else {alternative[field]=field=='next'||field=='from'?keys[2].id:77;}
     check(!accept(receiver,alternative));
     check(receiver.revision==1 && receiver.owner!.id==keys[0].id);
   }
   check(accept(receiver,r)&&receiver.stamp==sender.stamp);
   check(!accept(receiver,r));
 }
 final sender=make(3,0);
 final records=<Map<String,dynamic>>[];
 for(int i=0;i<33;i++){
   final r=copy(handoff(sender,keys[i%2],keys[1-i%2]));
   records.add(r);
   sender.remember(r);
 }
 check(sender.transfers.length==32);
 final offline=make(3,2);
 Ratchet.shift=30*86400000;
 check(!accept(offline,sender.transfers.first));
 check(offline.term==0);
 check(accept(offline,records.first));
 final checkpoint=Group.fromJson(copy(offline.toJson()));
 for(final r in sender.transfers){check(accept(checkpoint,copy(r)));}
 check(checkpoint.stamp==sender.stamp);
 final paths=<int>[];
 for(int count=1;count<=6;count++){
   int total=0;
   void visit(List<int> remaining,List<int> order){
     if(remaining.isNotEmpty){
       for(final n in remaining){visit([...remaining]..remove(n),[...order,n]);}
       return;
     }
     final v=make(3,2);
     final pending=<int,Map<String,dynamic>>{};
     for(final n in order){
        final r=records[n];
        pending[r['prev']]=r;
        while(pending.containsKey(v.term)){check(accept(v,pending.remove(v.term)!));}
     }
     check(v.term==count+1 && pending.isEmpty);
     total++;
   }
   visit(List.generate(count,(i)=>i),[]);
   paths.add(total);
 }
 print(jsonEncode({'ownership_schedules':paths,'small_transfer_bytes':sizes.first,'transfer_32_bytes':sizes.last,
  'stress_32_80_bytes':length(largest),'wrong_field_rejections':sizes.length*5,
  'stored_transfers':sender.transfers.length,'miss_33_from_last32_only':false,'restored_missing_first_success':true,
  'owner_chain_after_restart':checkpoint.term==sender.term,'replayed_snapshots_rejected':sizes.length}));
}
