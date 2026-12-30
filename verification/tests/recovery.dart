import 'group.dart' hide main, na, phone, check;
import 'parts.dart';
import 'package:crypto/crypto.dart' show sha256;
import 'groups.dart';
import 'binding.dart';
import 'dart:convert';
import 'dart:typed_data';
import 'dart:io';
import 'package:sodium/sodium_sumo.dart';
import 'crypto.dart';
import 'ratchet.dart';

final na=SodiumSumoInit.init() as SodiumSumo;
Account phone()=> Account.fromSeed(na,na.randombytes.buf(32));
void check(bool ok){if(!ok) throw StateError('fixture check failed');}
class Pair {
  final a=phone(),b=phone();
  late Ratchet x,y;
  Pair() {
    final k=Ratchet.invitation(b), secret=b.fresh(16);
    x=Ratchet.answer(a,b.card,Ratchet.offered(b,k.public,secret),
        print:Ratchet.fingerprint(k.public),secret:secret)!;
    final hi=a.sealFor(b.card,x.close(Uint8List(16)));
    final opened=Ratchet.accept(b,k,b.unseal(hi)!,secret:secret)!;
    y=opened.ratchet;
    check(opened.card.id==a.id && hi.length==4096);
    check(exchange(Uint8List(16),back:true)==4096);
    check(exchange(Uint8List(16))==4096 && x.certain && y.certain);
  }
  int exchange(Uint8List data,{bool back=false}) {
    final s=back?b:a, t=back?a:b;
    final enc=back?y:x,dec=back?x:y;
    final sealed=s.sealFor(t.card,enc.close(data));
    final result=dec.open(t.unseal(sealed)!)!;
    check(result.length==data.length && sameHash(hashOf(data),hashOf(result)));
    return sealed.length;
  }
}
Uint8List frame(List<int> plain)=>Uint8List.fromList([...Uint8List(16),...plain]);
int day=0;
dynamic relay(String op,String owner,{String? mid,Uint8List? body,int? seq}){
  File('request.json').writeAsStringSync(jsonEncode({'day':day,'op':op,'owner':owner,
    'mid':mid,'body':body==null?null:base64Encode(body),'seq':seq}));
  final result=Process.runSync('node',['--no-warnings','relay.mjs']);
  if(result.exitCode!=0)throw StateError(result.stderr);
  return jsonDecode(result.stdout);
}
Uint8List send(Pair pair,Map<String,dynamic> obj)=>
    pair.a.sealFor(pair.b.card,pair.x.close(frame(utf8.encode(jsonEncode(obj)))));
Map<String,dynamic> receive(Pair pair,dynamic row){
 final raw=pair.b.unseal(base64Decode(row['body']))!;
 final plain=pair.y.open(raw)!.sublist(16);
 final decoded=jsonDecode(utf8.decode(plain));
 if(decoded['k']=='pairs')return groupWords(plain)!;
 return decoded;
}
void save(Group g,Pair pair,int done){
 final f=File('state.tmp');
 f.writeAsStringSync(jsonEncode({'group':g.toJson(),'ratchet':pair.y.toJson(),'done':done}),flush:true);
 f.renameSync('state.json');
}
Map load()=>jsonDecode(File('state.json').readAsStringSync());
Map<String,dynamic> control(Map<String,dynamic> r)=>{'v':15,'k':'pairs','id':'b'*31+r['rev'].toString(),'o':'transfer','transfer':r};
void main(){
 final original=Pair();
 final serverBox=original.b.id;
 final creator=make(5,0);
 var returning=make(5,2);
 final first=handoff(creator,keys[0],keys[1]);
 final initial=send(original,control(first));
 final row=relay('send',serverBox,mid:'send-initial',body:initial);
 check(relay('send',serverBox,mid:'send-initial',body:initial)['repeat']==true);
 check(relay('fetch',serverBox).single['seq']==row['seq']);
 final late=original.x.close(Uint8List(19));
 check(original.y.open(original.x.close(Uint8List(25)))!=null);
 original.y.schedule(const Duration(minutes:60));
 final deadline=original.y.due;
 save(returning,original,0);
 final second=handoff(creator,keys[1],keys[3]);
 // A current peer retains the issued records through serialization.
 final carrier=make(5,4);
 check(accept(carrier,first)&&accept(carrier,second));
 File('peer.json').writeAsStringSync(jsonEncode(carrier.toJson()),flush:true);
 day=30;Ratchet.shift=day*86400000;
 check(relay('sweep',serverBox).isEmpty);
 final state=load();
 returning=Group.fromJson(state['group']);
 final obsolete=Ratchet.load(original.b,original.a.id,state['ratchet']);
 check(deadline!=null && obsolete.due==deadline);
 check(obsolete.open(late)==null);
 final retained=Group.fromJson(jsonDecode(File('peer.json').readAsStringSync()));
 check(retained.transfers.length==2);
 // Transport through a fresh confirmed test pair. The harness supplies
 // the authenticated endpoint binding rather than simulating the UI.
 final link=Pair();
 final owner=link.b.id;
 check(owner!=serverBox&&link.a.id!=original.a.id);
 final ask={'v':15,'k':'pairs','o':'lost','rev':returning.revision,'h':returning.stamp,'id':'f'*32};
 final request=link.b.sealFor(link.a.card,link.y.close(frame(utf8.encode(jsonEncode(ask)))));
 relay('send',link.a.id,mid:'recovery-request',body:request);
 final req=relay('fetch',link.a.id).single;
 final requestBody=jsonDecode(utf8.decode(link.x.open(link.a.unseal(base64Decode(req['body']))!)!.sublist(16)));
 check(requestBody['o']=='lost' && requestBody['rev']==1);
 relay('ack',link.a.id,seq:req['seq']);
 for(final r in retained.transfers){
   check(includes(r['state'],returning.me));
   relay('send',owner,mid:'handoff-${r["rev"]}',body:send(link,control(r)));
 }
 final batch=relay('fetch',owner) as List;
 check(batch.length==2);
 // Receiver disappears before saving. Reload its ratchet from the last checkpoint.
 save(returning,link,0);
 final firstRead=receive(link,batch.first);
 check(firstRead['transfer']['rev']==2);
 link.y=Ratchet.load(link.b,link.a.id,load()['ratchet']);
 check(accept(returning,receive(link,batch.first)['transfer']));
 save(returning,link,batch.first['seq']);
 // Crash after commit and before ACK. Checkpoint prevents duplicate application.
 final recovered=load();
 returning=Group.fromJson(recovered['group']);
 link.y=Ratchet.load(link.b,link.a.id,recovered['ratchet']);
 final repeat=relay('fetch',owner);
 check(repeat.first['seq']==recovered['done']&&returning.term==2);
 check(relay('ack',serverBox,seq:repeat.first['seq']).isEmpty);
 check(relay('fetch',owner).length==2);
 check(relay('ack',owner,seq:repeat.first['seq']).length==1);
 final next=relay('fetch',owner).single;
 check(accept(returning,receive(link,next)['transfer']));
 save(returning,link,next['seq']);
 check(relay('ack',owner,seq:next['seq']).isEmpty);
 check(returning.stamp==creator.stamp&&returning.owner!.id==keys[3].id);
 check(!accept(returning,first));
 // Voluntary exit of the former owner and a current-owner snapshot removing a member.
 final bye=keys[0].groupDecision(0,'');
 final departure={'v':15,'k':'pairs','id':'d'*32,'o':'bye','who':keys[0].id,'proof':bye};
 relay('send',owner,mid:'forwarded-exit',body:send(link,departure));
 final byeRow=relay('fetch',owner).single;
 final notice=receive(link,byeRow);
 final who=notice['who'];
 check(keys[2].validDecision(returning.members[who]!.card!,0,'',notice['proof']));
 returning.departures[who]=notice['proof'];
 check(returning.leave(who));
 save(returning,link,byeRow['seq']);
 relay('ack',owner,seq:byeRow['seq']);
 creator.leave(who); creator.leave(keys[1].id);creator.removals+=2;creator.revision++;
 final current=Pair();
 final currentBox=current.b.id;
 relay('send',currentBox,mid:'current-snapshot',body:send(current,{'v':15,'k':'pairs','id':'e'*32,...creator.list()}));
 final pending=relay('fetch',currentBox).single;
 final snapshot=receive(current,pending);
 check(returning.take(keys[3].id,snapshot));
 check(returning.stamp==creator.stamp && !returning.members[who]!.isIn);
 save(returning,current,pending['seq']);
 check(relay('ack',currentBox,seq:pending['seq']).isEmpty);
 // Fresh application traffic on the restored relationship.
 final author=keys[3].id;
 final message={'v':15,'k':'text','id':groupMessageId(author),'b':'ready','h':returning.stamp,'t':1802592000000,'n':'new owner','p':''};
 relay('send',currentBox,mid:'new-content',body:send(current,message));
 final item=relay('fetch',currentBox).single;
 final text=receive(current,item);
 check(text['b']=='ready'&&text['h']==returning.stamp&&wroteIt(author,text['id']));
 File('inbox.json').writeAsStringSync(jsonEncode(text),flush:true);
 save(returning,current,item['seq']);
 check(relay('ack',currentBox,seq:item['seq']).isEmpty);
 final capacity=relay('capacity',owner)['accepted'];
 check(capacity==600);
 check(Part.fits(18,31200)&& !Part.fits(18,31201)&& !Part.fits(19,1));
 final mid=groupMessageId(author);
 final originalBytes=BytesBuilder(),receivedBytes=BytesBuilder();
 int bytes=0;
 for(int i=0;i<19;i++){
   final data=na.randombytes.buf(i==18?31200:31600);
   final plain=Part(mid,mid,i,data).encode();
   originalBytes.add(data);
   final payload=frame(plain);
   final sealed=current.a.sealFor(current.b.card,current.x.close(payload));
   check(sealed.length==45056);
   relay('send',currentBox,mid:'file-$i',body:sealed);
   final piece=relay('fetch',currentBox).single;
   final opened=current.y.open(current.b.unseal(base64Decode(piece['body']))!)!;
   final part=Part.decode(current.a.id,opened.sublist(16))!;
   check(sameHash(hashOf(data),hashOf(part.bytes)));
   check(part.index==i&&wroteIt(author,part.file));
   receivedBytes.add(part.bytes);
   File('part-$i').writeAsBytesSync(part.bytes,flush:true);
   save(returning,current,piece['seq']);
   check(relay('ack',currentBox,seq:piece['seq']).isEmpty);
   bytes+=part.bytes.length;
 }
 check(bytes==600000);
 final descriptor={'v':15,'k':'document','id':mid,'t':1802592000001,'n':'new owner','p':'',
   'b':jsonEncode(['example.bin',bytes,sha256.convert(originalBytes.takeBytes()).toString()])};
 relay('send',currentBox,mid:'descriptor',body:send(current,descriptor));
 final envelope=relay('fetch',currentBox).single;
 final doc=receive(current,envelope);
 final meta=jsonDecode(doc['b']);
 check(doc['id']==mid&&meta[1]==receivedBytes.length&&meta[2]==sha256.convert(receivedBytes.takeBytes()).toString());
 save(returning,current,envelope['seq']);
 check(relay('ack',currentBox,seq:envelope['seq']).isEmpty);

 print(jsonEncode({'status':'PASS','offline_days':day,'old_queue_swept':true,'skipped_key_expired':true,
 'restored_deadline':true,'replayed_transfers':2,'restart_before_write':true,'restart_before_ack':true,
 'retained_owner_term':returning.term,'exit_and_removal':true,'remaining':returning.people.length,
 'wrong_box_ack_ignored':true,'new_payload_delivered':true,'media_roundtrip_bytes':bytes,
 'one_established_door_capacity':capacity}));
}
