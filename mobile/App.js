import { useState } from 'react';
import {
  KeyboardAvoidingView, Modal, Platform, Pressable, ScrollView, StyleSheet, Text,
  TextInput, useWindowDimensions, View,
} from 'react-native';
import { SafeAreaProvider, SafeAreaView } from 'react-native-safe-area-context';
import { StatusBar } from 'expo-status-bar';
import { createDemo, received, recordTask } from './demo';

const tabs = ['Inventory', 'Orders', 'Receiving', 'Counts'];

function Action({ label, onPress, secondary = false }) {
  return (
    <Pressable accessibilityRole="button" onPress={onPress}
      style={({ pressed }) => [styles.action, secondary && styles.secondary, pressed && styles.pressed]}>
      <Text style={[styles.actionText, secondary && styles.secondaryText]}>{label}</Text>
    </Pressable>
  );
}

function TaskRow({ name, detail, note, action, onPress }) {
  return (
    <View style={styles.row}>
      <View style={styles.rowCopy}>
        <Text style={styles.item}>{name}</Text>
        <Text style={styles.detail}>{detail}</Text>
        {note ? <Text style={styles.note}>{note}</Text> : null}
      </View>
      {action ? <Action label={action} onPress={onPress} /> : null}
    </View>
  );
}

function InventoryApp() {
  const { width } = useWindowDimensions();
  const [screen, setScreen] = useState('Inventory');
  const [data, setData] = useState(createDemo);
  const [task, setTask] = useState(null);
  const [quantity, setQuantity] = useState('');
  const [reference, setReference] = useState('');
  const [error, setError] = useState('');

  function openTask(nextTask, initial = '') {
    setQuantity(String(initial));
    setReference('');
    setError('');
    setTask(nextTask);
  }

  function save() {
    try {
      setData(recordTask(data, task, quantity, reference));
      setTask(null);
    } catch (problem) {
      setError(problem.message);
    }
  }

  const counts = {
    Orders: data.orders.filter(order => order.lines.some(line => line.filled < line.requested)).length,
    Receiving: data.purchases.filter(po => po.lines.some(line => received(line) < line.ordered)).length,
    Counts: Object.keys(data.items).length - Object.keys(data.counts).length,
  };

  return (
    <SafeAreaView style={styles.safe}>
      <StatusBar style="dark" />
      <View style={styles.header}>
        <View style={styles.headerContent}>
          <Text style={styles.brand}>Inventory</Text>
          <Text style={styles.badge}>TEST MODE</Text>
        </View>
        <View style={styles.tabs} accessibilityRole="tablist">
          {tabs.map(tab => (
            <Pressable key={tab} accessibilityRole="tab" accessibilityState={{ selected: screen === tab }}
              style={[styles.tab, screen === tab && styles.activeTab]} onPress={() => setScreen(tab)}>
              <Text style={[styles.tabLabel, screen === tab && styles.activeLabel]}>{tab}</Text>
              {counts[tab] ? <Text style={styles.tabCount}>{counts[tab]}</Text> : null}
            </Pressable>
          ))}
        </View>
      </View>
      <ScrollView style={styles.scroll} contentContainerStyle={styles.scrollContent}>
        <View style={styles.workspace}>
          <Text style={styles.heading}>{screen === 'Counts' ? 'Stock counts' : screen}</Text>
          <Text style={styles.description}>Sample records only. Changes reset when you close the app.</Text>
          <View style={[styles.groups, width >= 760 && styles.tabletGroups]}>
            {screen === 'Inventory' && (
              <View style={styles.group}>
                {Object.entries(data.items).map(([id, item]) => (
                  <TaskRow key={id} name={item.name} detail={`${item.onHand} on hand`} />
                ))}
              </View>
            )}
            {screen === 'Orders' && data.orders.map(order => (
              <View key={order.id} style={styles.group}>
                <Text style={styles.groupTitle}>{order.id}</Text>
                <Text style={styles.location}>{order.destination}</Text>
                {order.lines.map(line => {
                  const item = data.items[line.item];
                  const due = line.requested - line.filled;
                  const fillable = Math.min(due, item.onHand);
                  return <TaskRow key={line.item} name={item.name}
                    detail={`Requested ${line.requested} · Filled ${line.filled} · Due ${due}`}
                    note={line.basis || (due > item.onHand ? `Short ${due - item.onHand}` : '')}
                    action={fillable > 0 ? 'Fill' : null}
                    onPress={() => openTask({ kind: 'fill', group: order.id, item: line.item }, fillable)} />;
                })}
              </View>
            ))}
            {screen === 'Receiving' && data.purchases.map(po => (
              <View key={po.id} style={styles.group}>
                <Text style={styles.groupTitle}>{po.id}</Text>
                {po.lines.map(line => {
                  const total = received(line);
                  const due = line.ordered - total;
                  return <TaskRow key={line.item} name={data.items[line.item].name}
                    detail={`Ordered ${line.ordered} · Received ${total} · Due ${due}`}
                    note={line.receipts.at(-1)?.slip}
                    action={due ? 'Receive' : null}
                    onPress={() => openTask({ kind: 'receive', group: po.id, item: line.item })} />;
                })}
              </View>
            ))}
            {screen === 'Counts' && (
              <View style={styles.group}>
                {Object.entries(data.items).map(([id, item]) => {
                  const count = data.counts[id];
                  return <TaskRow key={id} name={item.name}
                    detail={count ? `Expected ${count.expected} · Counted ${count.counted}` : `${item.onHand} expected`}
                    note={count ? (count.expected === count.counted ? 'Matched' : 'Needs review') : 'Due for count'}
                    action={count ? 'Recount' : 'Count'}
                    onPress={() => openTask({ kind: 'count', item: id })} />;
                })}
              </View>
            )}
          </View>
        </View>
      </ScrollView>
      <Modal visible={Boolean(task)} transparent animationType="fade" onRequestClose={() => setTask(null)}>
        <KeyboardAvoidingView behavior={Platform.OS === 'ios' ? 'padding' : undefined} style={styles.overlay}>
          <View style={styles.dialog}>
            {task && (
              <>
                <Text style={styles.groupTitle}>{data.items[task.item].name}</Text>
                <Text style={styles.detail}>{task.kind === 'count' ? 'Physical quantity' : task.kind === 'fill' ? 'Quantity to fill' : 'Quantity received'}</Text>
                <TextInput accessibilityLabel="Quantity" style={styles.input} keyboardType="number-pad"
                  value={quantity} onChangeText={setQuantity} />
                {task.kind === 'receive' ? (
                  <>
                    <Text style={styles.detail}>Packing-slip reference</Text>
                    <TextInput accessibilityLabel="Packing-slip reference" style={styles.input}
                      autoCapitalize="characters" value={reference} onChangeText={setReference} />
                  </>
                ) : null}
                {error ? <Text accessibilityRole="alert" style={styles.error}>{error}</Text> : null}
                <View style={styles.dialogActions}>
                  <Action label="Cancel" secondary onPress={() => setTask(null)} />
                  <Action label="Save TEST entry" onPress={save} />
                </View>
              </>
            )}
          </View>
        </KeyboardAvoidingView>
      </Modal>
    </SafeAreaView>
  );
}

export default function App() {
  return <SafeAreaProvider><InventoryApp /></SafeAreaProvider>;
}

const styles = StyleSheet.create({
  safe: { flex: 1, backgroundColor: '#f3f7f7' },
  header: { backgroundColor: '#ffffff', borderBottomWidth: 1, borderColor: '#d6e2e3', paddingHorizontal: 14 },
  headerContent: { width: '100%', maxWidth: 1080, alignSelf: 'center', flexDirection: 'row', alignItems: 'center', gap: 14, paddingVertical: 13 },
  brand: { color: '#123b42', fontSize: 23, fontWeight: '700' },
  badge: { backgroundColor: '#fff1ce', color: '#695015', borderRadius: 6, paddingHorizontal: 8, paddingVertical: 4, fontSize: 12, fontWeight: '700' },
  tabs: { width: '100%', maxWidth: 1080, alignSelf: 'center', flexDirection: 'row', gap: 4, paddingBottom: 8 },
  tab: { minHeight: 48, flex: 1, justifyContent: 'center', alignItems: 'center', borderRadius: 8, paddingHorizontal: 2 },
  activeTab: { backgroundColor: '#d9eeec' },
  tabLabel: { color: '#354f54', fontWeight: '600', fontSize: 13 },
  activeLabel: { color: '#124b55', fontWeight: '700' },
  tabCount: { color: '#124b55', fontSize: 11, fontWeight: '700' },
  scroll: { flex: 1 },
  scrollContent: { padding: 16, paddingBottom: 28 },
  workspace: { width: '100%', maxWidth: 1080, alignSelf: 'center' },
  heading: { color: '#163339', fontSize: 28, fontWeight: '700' },
  description: { color: '#526469', marginTop: 4, marginBottom: 18 },
  groups: { gap: 12 },
  tabletGroups: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'flex-start' },
  group: { backgroundColor: '#ffffff', borderWidth: 1, borderColor: '#d6e2e3', borderRadius: 12, padding: 12, flexGrow: 1 },
  groupTitle: { color: '#163339', fontWeight: '700', fontSize: 18 },
  location: { color: '#526469', marginTop: 3 },
  row: { flexDirection: 'row', alignItems: 'center', gap: 8, paddingVertical: 10, borderBottomWidth: 1, borderColor: '#edf2f2' },
  rowCopy: { flex: 1 },
  item: { color: '#163339', fontWeight: '700', fontSize: 16 },
  detail: { color: '#40575b', marginTop: 4 },
  note: { color: '#155763', marginTop: 4, fontSize: 13 },
  action: { minHeight: 46, backgroundColor: '#124b55', borderRadius: 8, paddingHorizontal: 12, justifyContent: 'center', alignItems: 'center' },
  actionText: { color: '#ffffff', fontWeight: '700' },
  secondary: { backgroundColor: '#e6efef' },
  secondaryText: { color: '#124b55' },
  pressed: { opacity: 0.72 },
  overlay: { flex: 1, justifyContent: 'center', alignItems: 'center', padding: 16, backgroundColor: '#152c3180' },
  dialog: { width: '100%', maxWidth: 420, backgroundColor: '#ffffff', borderRadius: 14, padding: 18, gap: 10 },
  input: { color: '#163339', borderColor: '#92acb0', borderWidth: 1, borderRadius: 7, paddingHorizontal: 12, minHeight: 48, fontSize: 16 },
  dialogActions: { flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'flex-end', gap: 8, marginTop: 6 },
  error: { color: '#9b2929' },
});
