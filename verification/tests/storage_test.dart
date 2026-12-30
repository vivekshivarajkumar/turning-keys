// Copy into a temporary app/test folder alongside the unchanged app sources.
import 'dart:typed_data';
import 'package:flutter_test/flutter_test.dart';
import 'package:nudge/core/ratchets.dart';
import 'package:nudge/core/mailbox.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'ratchet_test.dart' as live;

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  test('preference snapshots preserve pending bytes, state and part cursor', () async {
    SharedPreferences.setMockInitialValues({});
    final p = await SharedPreferences.getInstance();
    final account = live.phone(), peer = live.phone();
    final box = await Mailboxes(account,p).make(peer:peer.id);
    final (a,b) = live.meet(box.account,peer);
    final sender=a.ratchet;
    final t=Talk(box.id,peer.id,sender);
    final store=Ratchets(account,p);
    await store.save(box,t);
    Map<String,Object> snapshot()=>{for(final k in p.getKeys()) k:p.get(k)!};
    final before=snapshot();
    final msg='a'*32, id='$msg-0';
    final packet=sender.close(Uint8List.fromList([1,2,3,4]));
    await store.save(box,t,packet:(id:id,wire:'attempt1',sealed:packet,at:DateTime.now().millisecondsSinceEpoch));
    final committed=snapshot();
    final body=committed.keys.singleWhere((k)=>k.startsWith('sealed-packet.'));
    final stage={...before,body:committed[body]!};
    await store.finish(box,peer.id,id,'attempt0',accepted:true);
    expect(snapshot(),committed);
    await store.finish(box,peer.id,id,'attempt1',accepted:true);
    final finished=snapshot(), retiring={...finished,body:committed[body]!};
    expect(finished.containsKey(body),isFalse);
    final checkpoints=[before,stage,committed,retiring,finished];
    for(int i=0;i<checkpoints.length;i++){
      SharedPreferences.setMockInitialValues(checkpoints[i]);
      final prefs=await SharedPreferences.getInstance();
      final boxes=Mailboxes(account,prefs), reopened=Ratchets(account,prefs);
      final mailbox=boxes[box.id]!;
      final pending=reopened.pending(mailbox,peer.id).toList();
      expect(pending.length,i==2 ? 1:0);
      expect(reopened.nextPart(mailbox,peer.id,msg),i>=3?1:0);
      expect(reopened.of(mailbox,peer.id).now!.toJson(),(i<2?a.ratchet:sender).toJson());
      if (i==2){
        expect(pending.single.sealed,packet);
        expect(b.ratchet.open(pending.single.sealed),[1,2,3,4]);
      } else {expect(prefs.containsKey(body),isFalse);}
    }
  });
}
