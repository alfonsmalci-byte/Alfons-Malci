package org.luna.autonoma;

import android.app.Activity;
import android.app.AlertDialog;
import android.text.InputType;
import android.text.Editable;
import android.text.TextWatcher;
import android.widget.AdapterView;
import android.view.View;
import android.widget.ArrayAdapter;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.Spinner;
import android.widget.TextView;

/** Explicit native form. Data and result remain in this dialog; it never sends or saves them. */
final class InventoryBalanceDialog {
    private InventoryBalanceDialog(){}

    static void show(Activity activity,WorkFormat format){
        LinearLayout form=new LinearLayout(activity);
        form.setOrientation(LinearLayout.VERTICAL);
        int padding=(int)(20*activity.getResources().getDisplayMetrics().density);
        form.setPadding(padding,0,padding,padding);
        ScrollView scroll=new ScrollView(activity);
        scroll.addView(form);
        EditText item=entry(activity,form,"Material",false);
        EditText ordered=entry(activity,form,"Cantidad pedida",true);
        Spinner orderedUnit=units(activity,form,"Unidad pedida");
        EditText delivered=entry(activity,form,"Cantidad entregada",true);
        Spinner deliveredUnit=units(activity,form,"Unidad entregada");
        TextView result=new TextView(activity);
        result.setTextSize(17);
        result.setTextIsSelectable(true);
        result.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        form.addView(result);
        TextWatcher dirty=new TextWatcher(){
            @Override public void beforeTextChanged(CharSequence s,int start,int count,int after){}
            @Override public void onTextChanged(CharSequence s,int start,int before,int count){result.setText("");}
            @Override public void afterTextChanged(Editable s){}
        };
        item.addTextChangedListener(dirty);
        ordered.addTextChangedListener(dirty);
        delivered.addTextChangedListener(dirty);
        AdapterView.OnItemSelectedListener changingUnit=new AdapterView.OnItemSelectedListener(){
            @Override public void onItemSelected(AdapterView<?> p,View v,int at,long id){result.setText("");}
            @Override public void onNothingSelected(AdapterView<?> p){result.setText("");}
        };
        orderedUnit.setOnItemSelectedListener(changingUnit);
        deliveredUnit.setOnItemSelectedListener(changingUnit);
        AlertDialog dialog=new AlertDialog.Builder(activity)
            .setTitle("Calcular material pendiente")
            .setView(scroll).setNegativeButton("Cerrar",null).setPositiveButton("Calcular",null).create();
        dialog.setOnShowListener(ignored->dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v->{
            try {
                InventoryBalance.Result checked=InventoryBalance.compare(item.getText().toString(),
                    ordered.getText().toString(),selected(orderedUnit),
                    delivered.getText().toString(),selected(deliveredUnit));
                result.setText(checked.render(format));
            } catch(IllegalArgumentException ex){
                result.setText(ex.getMessage());
            }
            result.post(()->scroll.smoothScrollTo(0,result.getBottom()));
        }));
        dialog.show();
    }

    private static EditText entry(Activity activity,LinearLayout form,String hint,boolean numeric){
        EditText view=new EditText(activity);
        view.setSingleLine(true);
        view.setHint(hint);
        view.setInputType(numeric?InputType.TYPE_CLASS_NUMBER|InputType.TYPE_NUMBER_FLAG_DECIMAL:InputType.TYPE_CLASS_TEXT);
        form.addView(view);
        return view;
    }

    private static Spinner units(Activity activity,LinearLayout form,String label){
        TextView name=new TextView(activity);
        name.setText(label);
        form.addView(name);
        Spinner view=new Spinner(activity);
        view.setContentDescription(label);
        InventoryBalance.Unit[] units=InventoryBalance.Unit.values();
        String[] names=new String[units.length+1];
        names[0]="Seleccionar unidad";
        for(int i=0;i<units.length;i++)names[i+1]=units[i].label;
        ArrayAdapter<String> adapter=new ArrayAdapter<>(activity,android.R.layout.simple_spinner_item,names);
        adapter.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
        view.setAdapter(adapter);
        form.addView(view);
        return view;
    }

    private static InventoryBalance.Unit selected(Spinner spinner){
        int index=spinner.getSelectedItemPosition();
        return index<=0?null:InventoryBalance.Unit.values()[index-1];
    }
}
